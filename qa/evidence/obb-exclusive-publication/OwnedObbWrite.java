import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Locale;

/** Diagnostic prelaunch only. The caller must keep every consumer stopped.
 * Never deletes or overwrites a destination, including on failure. A partial
 * file can remain; require a new disposable installation before retrying.
 * Not an atomic publication protocol or defense against external path swaps.
 */
public final class OwnedObbWrite {
    public static final String NAME = "main.1.org.raft.qa.transport.obb";
    public static final class Result {
        public final long bytes;
        public final boolean streamHash, persistedHash;
        private Result(long bytes) { this.bytes=bytes; streamHash=true; persistedHash=true; }
    }
    private static MessageDigest digest() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new AssertionError(e); }
    }
    private static byte[] decode(String s) {
        if (s==null || !s.matches("[0-9a-f]{64}")) throw new IllegalArgumentException("digest");
        byte[] b=new byte[32];
        for(int i=0;i<32;i++) b[i]=(byte)Integer.parseInt(s.substring(2*i,2*i+2),16);
        return b;
    }
    private static void check(boolean ok,String stage) throws IOException {
        if(!ok) throw new IOException(stage);
    }
    private static void budget(long start,long limit) throws IOException {
        check(System.nanoTime()-start<limit,"deadline");
    }
    /** Caller owns/validates the directory and source, with bounded input I/O.
     * Existing final path (including a symlink) fails CREATE_NEW atomically.
     * Result is returned ONLY after a fresh whole-file persisted reread.
     */
    public static Result write(Path directory, InputStream in, long length,
                               String sha256, long timeoutMillis) throws IOException {
        if(in==null || length<=0 || timeoutMillis<=0 || timeoutMillis>3600000)
            throw new IllegalArgumentException("bounds");
        byte[] expected=decode(sha256);
        check(Files.isDirectory(directory,LinkOption.NOFOLLOW_LINKS),"directory");
        Path target=directory.resolve(NAME);
        long start=System.nanoTime(), limit=timeoutMillis*1000000L;
        byte[] buf=new byte[65536]; long count=0;
        MessageDigest streamed=digest();
        // Unlike exists()+renameTo(), CREATE_NEW is exclusive at open time.
        // On all failures leave the file alone; never delete a foreign path.
        try(FileChannel out=FileChannel.open(target,StandardOpenOption.CREATE_NEW,
                                             StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)) {
            while(count<length) {
                budget(start,limit);
                int n=in.read(buf,0,(int)Math.min(buf.length,length-count));
                check(n>0 && n<=length-count,"short_or_invalid_stream");
                streamed.update(buf,0,n);
                ByteBuffer b=ByteBuffer.wrap(buf,0,n);
                while(b.hasRemaining()) { budget(start,limit); check(out.write(b)>0,"write_progress"); }
                count+=n;
            }
            budget(start,limit);
            check(in.read()==-1,"extra_stream_bytes");
            check(MessageDigest.isEqual(streamed.digest(),expected),"stream_hash");
            out.force(true);
            check(out.size()==length,"write_size");
        }
        long reread=0; MessageDigest persisted=digest();
        try(FileChannel f=FileChannel.open(target,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)) {
            check(f.size()==length,"persisted_size");
            ByteBuffer b=ByteBuffer.wrap(buf);
            for(;;) {
                budget(start,limit); b.clear(); int n=f.read(b);
                if(n==-1) break;
                check(n>0 && n<=length-reread,"read_progress_or_size");
                persisted.update(buf,0,n); reread+=n;
            }
            check(reread==length && f.size()==length,"persisted_size");
            check(MessageDigest.isEqual(persisted.digest(),expected),"persisted_hash");
        }
        budget(start,limit);
        return new Result(count);
    }
}
