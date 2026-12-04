// Authored YAML replacement diagnostic. JS model only; no Unity or C# compile.
function inspectReplacement(source) {
  const out=[];
  for(const [name,needle,expected] of [["dimension","if(flag)s=ReplaceOne","${1}18${2}"],["readability","if(!readable)s=ReplaceOne","${1}0${2}"]]){
    const lines=source.split("\n").map((s,i)=>({s,i})).filter(x=>x.s.includes(needle));
    if(lines.length!==1)throw Error("probe_source_shape");
    const {s,i}=lines[0],v=s.slice(s.lastIndexOf(',"')+2,s.lastIndexOf('"'));
    out.push({name,line:i+1,literal:v,single_backslash_numeric:/((^|[^\\])(?:\\\\)*)\\[1-9]/.test(v),expected_replacement:expected});
  }
  return out;
}
function replaceOneModel(source,rx,replacement){
  const matches=[...source.matchAll(rx)];
  if(matches.length!==1)throw Error("one_match_required");
  const m=matches[0];
  const value=replacement.replace(/\$\{([12])\}/g,(_,k)=>m[Number(k)]);
  return source.slice(0,m.index)+value+source.slice(m.index+m[0].length);
}
function runCases(){
  const cases=[];
  for(const nl of ["\n","\r\n"]){
    const base=["%YAML 1.1","Mesh:","  m_IsReadable: 1","  m_VertexData:","    m_Channels:","    - dimension: 3","      dimension: 2","    m_DataSize: 60",""].join(nl);
    const dp=/^([ \t]+dimension: )2(\r?)$/gm,rp=/^(  m_IsReadable: )1(\r?)$/gm;
    for(const [flag,readable] of [[true,true],[false,false],[true,false],[false,true]]){
      let s=base;
      if(flag)s=replaceOneModel(s,dp,"${1}18${2}");
      if(!readable)s=replaceOneModel(s,rp,"${1}0${2}");
      const want=base.replace("dimension: 2","dimension: "+(flag?18:2)).replace("m_IsReadable: 1","m_IsReadable: "+(readable?1:0));
      cases.push({case:(nl==="\n"?"LF":"CRLF")+":"+flag+":"+readable,pass:s===want});
    }
    for(const [name,mutate,rx] of [["absent_dimension",s=>s.replace("dimension: 2","dimension: 4"),dp],["duplicate_dimension",s=>s+"      dimension: 2"+nl,dp],["absent_readable",s=>s.replace("m_IsReadable: 1","m_IsReadable: 0"),rp],["duplicate_readable",s=>s+"  m_IsReadable: 1"+nl,rp]]){
      let pass=false;try{replaceOneModel(mutate(base),rx,"${1}18${2}")}catch(e){pass=e.message==="one_match_required"}
      cases.push({case:(nl==="\n"?"LF":"CRLF")+":"+name,pass});
    }
  }
  return cases;
}
export { inspectReplacement, runCases };
if (process.argv.includes('--selftest')) { const cases=runCases(); console.log(JSON.stringify({cases,passed:cases.filter(c=>c.pass).length})); if(cases.some(c=>!c.pass))process.exitCode=1; }
