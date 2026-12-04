// Independent source-free authored retry policy fixtures, no actual network.
// Reference producer blob 2802d6cc9a2c215fc3246dd5d38c162610795d1c.
function checkRetryPolicy(){
  const feed="https://nuget.samboy.dev/v3/index.json";
  const index="Unable to load the service index for source "+feed+".";
  const gateway="Response status code does not indicate success: 502 (Bad Gateway).";
  const line=(p,code,message)=>`${p}.csproj : error ${code}: ${message} [root.csproj]`;
  const good=[line("a","NU1301",index),line("a","NU1301",gateway)].join("\n");
  // JS reproduction of pinned Python retryable() for ASCII authored inputs only.
  const existing=(s,rc)=>{
    if(typeof s!=="string"||s.length>8*1024*1024||!Number.isInteger(rc)||rc!==1)return false;
    const errors=[...s.matchAll(/\berror\s+([A-Z]+[0-9]+):\s*([^\r\n]*)/g)];
    if(!errors.length)return false;
    let a=0,b=0;
    for(const [_,code,message] of errors){
      if(code!=="NU1301")return false;
      if(message.includes(index))a++;
      else if(message.includes(gateway))b++;
      else return false;
    }
    return a>0&&b>0;
  };
  // Conservative proposed diagnostic only. Fails closed on mixed warnings,
  // unrecognized error lines, extra message content, or different project pairs.
  // Production log grammar may contain additional forms; validate before use.
  const stricter=(s,rc)=>{
    if(!existing(s,rc))return false;
    const projects=new Map();
    for(const text of s.split(/\r?\n/)){
      if(/\b(?:warning|error)\s+NU1603\b/.test(text))return false;
      if(!/\berror\b/i.test(text))continue;
      const m=text.match(/^(.+?\.csproj)\s*:\s*error NU1301:\s*(.*?)\s*(?:\[[^\]\r\n]+\.csproj\])?\s*$/);
      if(!m)return false;
      const project=m[1],message=m[2].trim();
      const pair=projects.get(project)||[0,0];
      if(message===index)pair[0]++;
      else if(message===gateway)pair[1]++;
      else return false;
      projects.set(project,pair);
    }
    return projects.size>0&&[...projects.values()].every(([a,b])=>a>0&&a===b);
  };
  const fixtures=[
    ["observed_pair",good,1,true,true],
    ["two_projects",good+"\n"+good.replaceAll("a.csproj","b.csproj"),1,true,true],
    ["split_project",line("a","NU1301",index)+"\n"+line("b","NU1301",gateway),1,true,false],
    ["unbalanced",good+"\n"+line("a","NU1301",index),1,true,false],
    ["version_fallback",good+"\nroot.csproj : warning NU1603: fallback version selected.",1,true,false],
    ["uncoded_build_error",good+"\nerror: fatal package integrity check failed",1,true,false],
    ["extra_index_text",good.replace(index,index+" other failure"),1,true,false],
    ["extra_gateway_text",good.replace(gateway,gateway+" unexpected detail"),1,true,false],
    ["other_feed",good.replace(feed,"https://example.invalid/v3/index.json"),1,false,false],
    ["other_http",good.replace("502 (Bad Gateway)","401 (Unauthorized)"),1,false,false],
    ["compiler_error",good+"\nerror CS0246: missing symbol",1,false,false],
    ["missing_package",good+"\nerror NU1101: missing package",1,false,false],
    ["timeout",good,124,false,false],
    ["success",good,0,false,false],
    ["missing_status",line("a","NU1301",index),1,false,false],
    ["missing_index",line("a","NU1301",gateway),1,false,false],
    ["benign_warning",good+"\nroot.csproj : warning NU1900: vulnerability data unavailable",1,true,true]
  ];
  const results=fixtures.map(([name,s,rc,wantOld,wantStrict])=>({name,existing:existing(s,rc),stricter:stricter(s,rc),pass:existing(s,rc)===wantOld&&stricter(s,rc)===wantStrict}));
  if(!results.every(r=>r.pass))throw Error(JSON.stringify(results.filter(r=>!r.pass)));
  return {fixture_count:results.length,passed:results.filter(r=>r.pass).length,broad_retry_boundaries:results.filter(r=>r.existing&&!r.stricter).map(r=>r.name),results,actual_restore:false,production_classifier_modified:false,scope:"ASCII fixture reproduction of pinned retry eligibility; not a package admission or actual dependency restoration test."};
}
console.log(JSON.stringify(checkRetryPolicy(),null,2));
