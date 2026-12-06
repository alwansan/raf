// Private RGB capture diagnostic. Never publish raw data or coordinates.
// Separate finite numeric differences, bitwise differences, NaN and infinity.
import fs from "node:fs";
function census(captures){
 const N=256,need=(x,l)=>{if(!x)throw Error(l)};
 need(Array.isArray(captures)&&captures.length===24&&captures.every(b=>b instanceof Uint8Array&&b.byteLength===N*16),"capture_shape");
 const rows=captures.map(b=>{const d=new DataView(b.buffer,b.byteOffset,b.byteLength);return Array.from({length:N},(_,i)=>({v:Array.from({length:3},(_,j)=>d.getFloat32(i*16+j*4,true)),bits:Array.from({length:3},(_,j)=>d.getUint32(i*16+j*4,true))}))});
 const finite=p=>p.v.every(Number.isFinite),eq=(a,b)=>a.every((x,i)=>x===b[i]);
 function classify(a){
   const q={finite_rgb:0,black_finite_rgb:0,white_finite_rgb:0,nonfinite_rgb:0,nan_rgb_pixels:0,positive_inf_rgb_pixels:0,negative_inf_rgb_pixels:0,nan_channels:0,positive_inf_channels:0,negative_inf_channels:0};
   for(const p of a){
     if(finite(p)){q.finite_rgb++;if(eq(p.v,[0,0,0]))q.black_finite_rgb++;if(eq(p.v,[1,1,1]))q.white_finite_rgb++;}
     else{q.nonfinite_rgb++;for(const [v,k] of [[NaN,"nan"],[Infinity,"positive_inf"],[-Infinity,"negative_inf"]]){const n=p.v.filter(x=>Object.is(x,v)).length;if(n){q[k+"_rgb_pixels"]++;q[k+"_channels"]+=n}}}
   }need(q.finite_rgb+q.nonfinite_rgb===N,"class_partition");return q;
 }
 function compare(a,b){
   const q={both_finite:0,finite_numeric_equal:0,finite_bit_equal:0,finite_numeric_different:0,one_nonfinite:0,both_nonfinite:0,nonfinite_mask_equal:0,nonfinite_rgb_bit_equal:0,all_rgb_bit_equal:0};
   for(let i=0;i<N;i++){
     const x=a[i],y=b[i],f=finite(x),g=finite(y),same=eq(x.bits,y.bits);if(same)q.all_rgb_bit_equal++;
     if(f&&g){q.both_finite++;if(eq(x.v,y.v))q.finite_numeric_equal++;else q.finite_numeric_different++;if(same)q.finite_bit_equal++}
     else if(f!==g)q.one_nonfinite++;
     else{q.both_nonfinite++;if(eq(x.v.map(Number.isFinite),y.v.map(Number.isFinite)))q.nonfinite_mask_equal++;if(same)q.nonfinite_rgb_bit_equal++}
   }
   need(q.both_finite+q.one_nonfinite+q.both_nonfinite===N&&q.finite_numeric_equal+q.finite_numeric_different===q.both_finite&&q.all_rgb_bit_equal===q.finite_bit_equal+q.nonfinite_rgb_bit_equal,"pair_partition");return q;
 }
 return {schema:"SKYBOX_RGB_NONFINITE_CENSUS_V1",pixels_per_capture:N,views:Array.from({length:6},(_,f)=>{const [a,a2,b,b2]=rows.slice(f*4,f*4+4);return {view_ordinal:f,captures:[a,a2,b,b2].map(classify),repeat_a:compare(a,a2),repeat_b:compare(b,b2),dual_clear:compare(a,b)}}),source_payload_exported:false,alpha_analyzed:false,original_equivalence_verified:false,runtime_game_verified:false};
}
function selfTest(){
 const a=new Uint8Array(4096);
 const word=(b,offset,u)=>{const c=b.slice();new DataView(c.buffer).setUint32(offset,u,true);return c};
 const args=(a,a2=a,b=a,b2=b)=>Array.from({length:6},()=>[a,a2,b,b2]).flat();
 let n=0;function good(v,p){if(!p(census(v).views[0]))throw Error("positive");n++}
 function bad(v){let fail=false;try{census(v)}catch{fail=true}if(!fail)throw Error("negative");n++}
 good(args(a),q=>q.captures[0].black_finite_rgb===256&&q.repeat_a.finite_bit_equal===256);
 const b=word(a,0,0x7fc00001);good(args(b),q=>q.captures[0].nan_rgb_pixels===1&&q.repeat_a.both_nonfinite===1&&q.repeat_a.nonfinite_rgb_bit_equal===1&&q.repeat_a.finite_numeric_equal===255);
 const c=word(b,0,0x7fc00002);good(args(b,c),q=>q.repeat_a.nonfinite_mask_equal===1&&q.repeat_a.nonfinite_rgb_bit_equal===0&&q.repeat_a.finite_numeric_different===0);
 good(args(a,b),q=>q.repeat_a.one_nonfinite===1&&q.repeat_a.both_nonfinite===0);
 const d=word(word(a,0,0x7f800000),4,0xff800000);good(args(d),q=>q.captures[0].positive_inf_rgb_pixels===1&&q.captures[0].negative_inf_rgb_pixels===1&&q.captures[0].nonfinite_rgb===1&&q.repeat_a.nonfinite_rgb_bit_equal===1);
 good(args(a,word(a,0,0x80000000)),q=>q.repeat_a.finite_numeric_equal===256&&q.repeat_a.finite_bit_equal===255);
 good(args(a,word(a,0,0x3f800000)),q=>q.repeat_a.finite_numeric_different===1);
 const j=word(word(b,4,0x7fc00001),0,0);good(args(b,j),q=>q.repeat_a.both_nonfinite===1&&q.repeat_a.nonfinite_mask_equal===0);
 good(args(a,word(a,12,0x7fc00001)),q=>q.repeat_a.all_rgb_bit_equal===256&&q.captures[1].finite_rgb===256);
 good(args(b,b,a,a),q=>q.dual_clear.one_nonfinite===1&&q.repeat_a.nonfinite_rgb_bit_equal===1);
 bad(args(a).slice(1));const wrong=args(a);wrong[0]=new Uint8Array(8);bad(wrong);bad(Array(24).fill("not bytes"));return n;
}
function decode(s){if(typeof s!=="string"||s.length!==5464||!/^[A-Za-z0-9+/]+={0,2}$/.test(s))throw Error("base64");const b=Buffer.from(s,"base64");if(b.length!==4096||b.toString("base64")!==s)throw Error("base64_canonical");return b;}
try {const args=process.argv.slice(2);if(args.length===1&&args[0]==="--self-test"){console.log("SKYBOX_NONFINITE_CONTROLS_PASS",selfTest());}else{if(args.length!==2||args[0]!=="--private-receipt")throw Error("arguments");const st=fs.lstatSync(args[1]);if(!st.isFile()||st.isSymbolicLink()||st.size>4*1024*1024)throw Error("receipt");const q=JSON.parse(fs.readFileSync(args[1],"utf8"));if(q.status!=="OBSERVED"||q.phase!=="complete"||q.backend!=="Vulkan"||!Array.isArray(q.rows)||q.rows.length!==6)throw Error("receipt_scope");const r=q.rows.filter(x=>x.label==="source");if(r.length!==1||r[0].settings_exact!==true||!Array.isArray(r[0].sky_base64)||r[0].sky_base64.length!==24)throw Error("source_row");console.log(JSON.stringify(census(r[0].sky_base64.map(decode))));}}catch{console.error("SKYBOX_NONFINITE_CENSUS_INCONCLUSIVE");process.exitCode=2;}
