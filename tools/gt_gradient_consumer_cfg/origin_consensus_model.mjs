// Independent source-free specification model, not execution of the C# scanner.
function originConsensus(values){
  const unknown={kind:0,consumer:-1,array:-1,arg:-1,index:-1,root:false};
  if(values.length===0||values.length>32)return unknown;
  if(values.length===1)return values[0];
  function admitted(x){return x.kind===2&&x.arg>=0||x.kind===6&&x.arg>=0&&x.array<0&&x.consumer<0&&!x.root&&x.index>=0||x.kind===7&&x.index>=0;}
  const v=values[0];
  const keys=["kind","consumer","array","arg","index","root"];
  return values.every(x=>admitted(x)&&keys.every(k=>x[k]===v[k]))?v:unknown;
}
function modelControls(){
  const o=(kind,over={})=>({kind,consumer:-1,array:-1,arg:-1,index:-1,root:false,...over});
  const a=o(2,{arg:0}),b=o(2,{arg:1}),f=o(3,{consumer:0}),r=o(4,{consumer:0,root:true}),e=o(6,{arg:0,index:1}),e2=o(6,{arg:0,index:2}),d=o(6,{arg:0}),c=o(7,{index:1}),u=o(0);
  const cases=[
    ["single_dynamic_index",[d],6],["multi_dynamic_index",[d,d],0],["different_args",[a,b],0],["same_arg",[a,a],2],["equal_field_token",[f,f],0],["equal_root_category",[r,r],0],["same_known_element",[e,e],6],["different_known_element",[e,e2],0],["same_constant",[c,c],7],["unknown_path",[a,u],0],["no_predecessor",[],0],["too_many_predecessors",Array(33).fill(a),0]];
  return cases.map(([name,values,expected])=>{const actual=originConsensus(values).kind;if(actual!==expected)throw Error("Model failed "+name);return {name,expected_kind:expected,actual_kind:actual};});
}
console.log(JSON.stringify(modelControls(),null,2));
