// Independent bounded diagnostic, authored cases only. Not an asset admission gate.
function classifyArrayPng({suffix,fileId,meta,header}) {
  // Diagnostic for the existing B46 PNG array importer route ONLY.
  // Never reports original GUIDs, property names, dimensions or data.
  if (typeof suffix!=="string"||suffix.toLowerCase()!==".png") return "OUTSIDE_PNG_SCOPE";
  if (typeof fileId!=="number"||!Number.isSafeInteger(fileId)||fileId!==18700000) return "ARRAY_FILE_ID";
  if (typeof meta!=="string"||meta.length>4*1024*1024) return "META_INPUT";
  if (!/^TextureImporter:[ \t]*$/m.test(meta)) return "IMPORTER_ROOT";
  const v={};
  for (const k of ["textureShape","flipbookRows","flipbookColumns"]) {
    const hits=[...meta.matchAll(new RegExp("^[ \\t]*"+k+":[ \\t]*(\\d+)[ \\t]*$","gm"))];
    if(hits.length!==1) return k==="textureShape"?"SHAPE_FIELD":k==="flipbookRows"?"ROWS_FIELD":"COLUMNS_FIELD";
    const n=Number(hits[0][1]);
    if(!Number.isSafeInteger(n))return "INTEGER_EXTENT";
    v[k]=n;
  }
  if(v.textureShape!==4)return "ARRAY_SHAPE";
  const rows=v.flipbookRows,cols=v.flipbookColumns;
  if(rows<1||cols<1||rows>2048||cols>2048||rows*cols>2048)return "GRID_EXTENT";
  if (!(header instanceof Uint8Array)||header.length!==24)return "HEADER_LENGTH";
  if (![137,80,78,71,13,10,26,10].every((n,i)=>header[i]===n))return "PNG_SIGNATURE";
  const d=new DataView(header.buffer,header.byteOffset,header.byteLength);
  if(d.getUint32(8)!==13||![73,72,68,82].every((n,i)=>header[12+i]===n))return "IHDR";
  const w=d.getUint32(16),h=d.getUint32(20);
  if(w<1||h<1||w>16384||h>16384)return "IMAGE_EXTENT";
  if(w%cols!==0||h%rows!==0||w/cols<1||h/rows<1)return "GRID_DIVISIBILITY";
  return "PNG_ARRAY_HEADER_ELIGIBLE";
}
function header(w=32,h=32) {
  const a=Uint8Array.from([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82,0,0,0,0,0,0,0,0]);
  const d=new DataView(a.buffer);d.setUint32(16,w);d.setUint32(20,h);return a;
}
function selfTest() {
  const meta="TextureImporter:\n  textureShape: 4\n  flipbookRows: 2\n  flipbookColumns: 2\n";
  const base={suffix:".png",fileId:18700000,meta,header:header()};
  const changed=(i,n)=>{const h=header();h[i]=n;return h};
  const cases=[
    ["valid",{},"PNG_ARRAY_HEADER_ELIGIBLE"],
    ["uppercase",{suffix:".PNG"},"PNG_ARRAY_HEADER_ELIGIBLE"],
    ["not_png",{suffix:".asset"},"OUTSIDE_PNG_SCOPE"],
    ["wrong_id",{fileId:2800000},"ARRAY_FILE_ID"],
    ["missing_meta",{meta:null},"META_INPUT"],
    ["wrong_importer",{meta:meta.replace("TextureImporter","NativeFormatImporter")},"IMPORTER_ROOT"],
    ["missing_shape",{meta:meta.replace("  textureShape: 4\n","")},"SHAPE_FIELD"],
    ["duplicate_shape",{meta:meta+"  textureShape: 4\n"},"SHAPE_FIELD"],
    ["missing_rows",{meta:meta.replace("  flipbookRows: 2\n","")},"ROWS_FIELD"],
    ["duplicate_cols",{meta:meta+"  flipbookColumns: 2\n"},"COLUMNS_FIELD"],
    ["unsafe_integer",{meta:meta.replace("Rows: 2","Rows: 9007199254740993")},"INTEGER_EXTENT"],
    ["flat_shape",{meta:meta.replace("Shape: 4","Shape: 1")},"ARRAY_SHAPE"],
    ["zero_rows",{meta:meta.replace("Rows: 2","Rows: 0")},"GRID_EXTENT"],
    ["too_many_slices",{meta:meta.replace("Rows: 2","Rows: 1025")},"GRID_EXTENT"],
    ["short_header",{header:header().slice(0,23)},"HEADER_LENGTH"],
    ["bad_signature",{header:changed(0,0)},"PNG_SIGNATURE"],
    ["bad_ihdr_name",{header:changed(12,0)},"IHDR"],
    ["bad_ihdr_length",{header:changed(11,12)},"IHDR"],
    ["zero_width",{header:header(0,32)},"IMAGE_EXTENT"],
    ["large_height",{header:header(32,16385)},"IMAGE_EXTENT"],
    ["indivisible_width",{header:header(31,32)},"GRID_DIVISIBILITY"],
    ["indivisible_height",{header:header(32,31)},"GRID_DIVISIBILITY"]
  ];
  return cases.map(([name,delta,expected])=>({name,expected,observed:classifyArrayPng({...base,...delta})}));
}
export { classifyArrayPng, selfTest };
if (process.argv.includes('--selftest')) {
  const cases = selfTest();
  console.log(JSON.stringify({cases,passed:cases.filter(x=>x.expected===x.observed).length,total:cases.length}));
  if(cases.some(x=>x.expected!==x.observed)) process.exitCode=1;
}
