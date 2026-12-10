import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public final class OwnedObbWriteTest {
    private static final byte[] DATA = new byte[200003];
    static { for(int i=0;i<DATA.length;i++) DATA[i]=(byte)(i*37+13); }
    private static final String SHA=hash(DATA);
    static String hash(byte[] b) {
        try { StringBuilder s=new StringBuilder(); for(byte v:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format("%02x",v&255));return s.toString(); }
        catch(Exception e){throw new AssertionError(e);}
    }
    interface Trial { void run(Path dir) throws Exception; }
    static void need(boolean ok){if(!ok)throw new AssertionError("condition");}
    static void reject(Trial t,Path p) throws Exception { try{t.run(p);throw new AssertionError("false admission");}catch(IOException|IllegalArgumentException expected){} }
    static Path dest(Path d){return d.resolve(OwnedObbWrite.NAME);}
    static void exact(Path d,byte[] data)throws Exception{need(Arrays.equals(Files.readAllBytes(dest(d)),data));}
    static OwnedObbWrite.Result write(Path d,byte[] b,long size,String sha)throws Exception{return OwnedObbWrite.write(d,new ByteArrayInputStream(b),size,sha,10000);}
    static void good(Path d)throws Exception{OwnedObbWrite.Result r=write(d,DATA,DATA.length,SHA);need(r.bytes==DATA.length&&r.streamHash&&r.persistedHash);exact(d,DATA);}
    static int count=0;
    static void test(String name,Trial t)throws Exception{
        Path d=Files.createTempDirectory("obb-exclusive-");
        try{t.run(d);count++;System.out.println("PASS "+name);}
        finally{try(java.util.stream.Stream<Path> s=Files.walk(d)){for(Path p:(Iterable<Path>)s.sorted(Comparator.reverseOrder())::iterator)Files.deleteIfExists(p);}}
    }
    public static void main(String[] args)throws Exception{
        test("fresh_exact",OwnedObbWriteTest::good);
        test("existing_final_unchanged",d->{byte[] b={1,2,3};Files.write(dest(d),b);reject(OwnedObbWriteTest::good,d);exact(d,b);});
        test("existing_equal_file_not_readmitted",d->{good(d);reject(OwnedObbWriteTest::good,d);exact(d,DATA);});
        test("foreign_part_untouched",d->{Path p=d.resolve("qa-payload.part");Files.write(p,new byte[]{7});good(d);need(Arrays.equals(Files.readAllBytes(p),new byte[]{7}));});
        test("symlink_target_untouched",d->{Path victim=d.resolve("victim");Files.write(victim,new byte[]{9});Files.createSymbolicLink(dest(d),victim);reject(OwnedObbWriteTest::good,d);need(Files.isSymbolicLink(dest(d)));need(Arrays.equals(Files.readAllBytes(victim),new byte[]{9}));});
        test("directory_target_untouched",d->{Files.createDirectory(dest(d));reject(OwnedObbWriteTest::good,d);need(Files.isDirectory(dest(d)));});
        test("short_stream_rejected",d->{reject(x->write(x,DATA,DATA.length+1,SHA),d);need(Files.size(dest(d))==DATA.length);reject(OwnedObbWriteTest::good,d);exact(d,DATA);});
        test("long_stream_rejected",d->{reject(x->write(x,DATA,DATA.length-1,SHA),d);need(Files.size(dest(d))==DATA.length-1);});
        test("wrong_hash_rejected",d->{byte[] b=DATA.clone();b[100]^=1;reject(x->write(x,b,b.length,SHA),d);exact(d,b);});
        test("invalid_digest_no_file",d->{reject(x->write(x,DATA,DATA.length,"bad"),d);need(!Files.exists(dest(d)));});
        test("invalid_length_no_file",d->{reject(x->write(x,DATA,0,SHA),d);need(!Files.exists(dest(d)));});
        test("stream_exception_leaves_unadmitted_partial",d->{InputStream broken=new InputStream(){int n;public int read()throws IOException{throw new IOException("break");}public int read(byte[] b,int off,int len)throws IOException{if(n++>0)throw new IOException("break");Arrays.fill(b,off,off+10,(byte)42);return 10;}};reject(x->OwnedObbWrite.write(x,broken,DATA.length,SHA,10000),d);need(Files.size(dest(d))==10);reject(OwnedObbWriteTest::good,d);});
        test("deadline_rejects_late_source",d->{InputStream slow=new ByteArrayInputStream(DATA){public synchronized int read(byte[] b,int o,int n){try{Thread.sleep(30);}catch(InterruptedException e){Thread.currentThread().interrupt();}return super.read(b,o,n);}};reject(x->OwnedObbWrite.write(x,slow,DATA.length,SHA,1),d);need(Files.exists(dest(d)));});
        test("simultaneous_writers_single_winner",d->{ExecutorService pool=Executors.newFixedThreadPool(8);CountDownLatch start=new CountDownLatch(1);AtomicInteger wins=new AtomicInteger(),collisions=new AtomicInteger();try{List<Future<?>> fs=new ArrayList<>();for(int i=0;i<8;i++){fs.add(pool.submit(()->{start.await();try{write(d,DATA,DATA.length,SHA);wins.incrementAndGet();}catch(FileAlreadyExistsException e){collisions.incrementAndGet();}return null;}));}start.countDown();for(Future<?> f:fs)f.get(10,TimeUnit.SECONDS);need(wins.get()==1&&collisions.get()==7);exact(d,DATA);}finally{pool.shutdownNow();}});
        System.out.println("OWNED_OBB_EXCLUSIVE_PASS controls="+count+" actual_host_filesystem=true android=false original_game=false atomic_publication=false");
    }
}
