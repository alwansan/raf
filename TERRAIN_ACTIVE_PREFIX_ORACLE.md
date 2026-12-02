# Authored terrain active-layer count and padded slots — host oracle receipt

Date: 2026-12-02. Branch: qa/android-emulator. Parent: `c4b51631eeae3bf30057a3c509cebdd60eff358f`.

**HOST_ORACLE_PASS / GPU_NOT_PREPARED_OR_OBSERVED**. The preceding exact-binary indirection comparator is pending: check suite 126964661017 was queued and no check-runs or commit-filtered workflow runs returned. No duplicate dispatch. Latest check-suite observation: [{"id":126964661017,"status":"queued","conclusion":null}]. Retained actual [46941444046](https://github.com/alwansan/raf/actions/runs/46941444046/job/143676789330) Lavapipe is unchanged.

## Purpose

The accepted indirection fixture used eight active slots per terrain. Test a separate issue: correct explicit active-prefix length, ignoring nonzero padding weights, without treating an inactive sentinel as a real image-array layer. Three authored terrains have 3, 5, and 8 slots and share some of 12 authored texture identities. These counts and padding conventions are **not** claims about the game's data or Unity. Admit 1..8 active slots and uint32 sentinel 0xffffffff in every inactive slot; reject invalid active IDs, invalid counts, malformed length and noncanonical padding before any GPU dispatch. Duplicate valid IDs are not forbidden by this authored contract. Controls that deliberately extend the active prefix substitute valid poison layer 11 instead of dereferencing a sentinel; no out-of-bounds GPU access is intended. Do not add new original source admission or relax any existing gates.

## Actual host calculation

Two calculation paths (vector/Number vs explicit prefix/BigInt accumulation) matched all 1536 position/case records. 3 valid rows admitted, 9 malformed rows rejected, duplicate active identity accepted in the fixture contract. Baseline: 120 positions contain nonzero inactive raw weights, 24 zero-effective-weight positions, 8 with nonzero padding despite zero active sum. The latter verify that fallback must depend on active weights, not total raw weights.

| Case | Count delta | Identity delta | Active weight delta | Sum delta | Material delta | Any delta |
|---|---:|---:|---:|---:|---:|---:|
| normal | 0 | 0 | 0 | 0 | 0 | 0 |
| all_slots | 128 | 128 | 120 | 120 | 120 | 128 |
| round_down_group | 128 | 128 | 100 | 100 | 100 | 128 |
| wrong_count | 192 | 192 | 176 | 176 | 176 | 192 |
| nonzero_count | 192 | 192 | 172 | 172 | 172 | 192 |
| drop_last | 192 | 192 | 140 | 140 | 140 | 192 |
| wrong_fallback | 0 | 0 | 0 | 0 | 24 | 24 |
| restored | 0 | 0 | 0 | 0 | 0 | 0 |

856 aggregate changed positions, 192 positions per case; normal/restored equal. Host-only arithmetic, no actual GPU, compiled SPIR-V, original payload, Unity import/runtime, or native phone measurement. The two paths share the authored input generators, not an independent source of truth for original game data.

## Reproduce offline

Copy the following block into a .cjs file and run with Node.js. No network, packages, original assets or credentials required. Executed equivalent function twice in this session; final receipt checks match. Expected JSON result is represented by the table above.

```javascript
function test(assert){
 const PAD=0xffffffff,records=[{count:3,ids:[7,2,9,PAD,PAD,PAD,PAD,PAD]},{count:5,ids:[3,9,6,2,11,PAD,PAD,PAD]},{count:8,ids:[4,1,10,0,5,7,8,3]}];
 const modes=["normal","all_slots","round_down_group","wrong_count","nonzero_count","drop_last","wrong_fallback","restored"],counts=[3,5,8];
 function admit(r){return Number.isInteger(r.count)&&r.count>=1&&r.count<=8&&Array.isArray(r.ids)&&r.ids.length===8&&r.ids.every((v,j)=>Number.isInteger(v)&&(j<r.count?v>=0&&v<12:v===PAD));}
 function color(id,x,y){return [9+17*id+7*x+3*y,17+13*id+5*x+9*y,21+15*id+11*x+7*y];}
 function weights(t,x,y){return Array.from({length:8},(_,j)=>(x===0&&y===0&&j<counts[t])||(x===3&&y===3)||((x+y+j+t)%7===0)?0:7+(43*x+29*y+37*j+61*t+7*x*y)%181);}
 function reference(m,t,i){
  const x=i%8,y=Math.floor(i/8),r=records[t],w=weights(t,x>>1,y>>1);
  let n=r.count;if(m===1)n=8;if(m===2)n=Math.max(1,Math.floor(n/4)*4);if(m===3)n=records[(t+1)%3].count;if(m===4)n=Math.max(1,w.filter(v=>v!==0).length);if(m===5)n=Math.max(1,n-1);
  const ids=Array.from({length:8},(_,j)=>j<n?(j<r.count?r.ids[j]:11):PAD),used=w.map((v,j)=>j<n?v:0),colors=ids.map(id=>id===PAD?[0,0,0]:color(id,x%4,y%4));
  const den=used.reduce((a,b)=>a+b,0),acc=[0,0,0];for(let j=0;j<8;j++)for(let k=0;k<3;k++)acc[k]+=used[j]*colors[j][k];
  const rgb=den?acc.map(v=>Math.floor((v+Math.floor(den/2))/den)):colors[m===6?n-1:0];return {n,ids,used,den,rgb};
 }
 function oracle(m,t,i){
  const r=records[t],x=i%8,y=Math.floor(i/8),w=weights(t,x>>1,y>>1);
  const variants=[r.count,8,Math.max(1,4*Math.floor(r.count/4)),records[(t+1)%3].count,Math.max(1,w.reduce((a,v)=>a+Number(v>0),0)),Math.max(1,r.count-1),r.count,r.count];
  const n=variants[m],ids=Array(8).fill(PAD),used=Array(8).fill(0),acc=[0n,0n,0n];let den=0n;
  for(let j=0;j<n;j++){const id=j<r.count?r.ids[j]:11;assert(id>=0&&id<12);ids[j]=id;used[j]=w[j];den+=BigInt(w[j]);const c=color(id,x%4,y%4);for(let k=0;k<3;k++)acc[k]+=BigInt(w[j])*BigInt(c[k]);}
  const rgb=den===0n?color(ids[m===6?n-1:0],x%4,y%4):acc.map(v=>Number((v+den/2n)/den));return {n,ids,used,den:Number(den),rgb};
 }
 assert(records.every(admit));
 const bad=[{count:0,ids:records[0].ids},{count:9,ids:records[0].ids},{count:3.5,ids:records[0].ids},{count:3,ids:[7,2,PAD,PAD,PAD,PAD,PAD,PAD]},{count:3,ids:[7,2,12,PAD,PAD,PAD,PAD,PAD]},{count:3,ids:[7,2,-1,PAD,PAD,PAD,PAD,PAD]},{count:3,ids:[7,2,9,0,PAD,PAD,PAD,PAD]},{count:3,ids:[7,2,9,PAD,PAD,PAD,PAD]},{count:3,ids:[7,2,9,PAD,PAD,PAD,PAD,"4294967295"]}];
 assert(bad.every(r=>!admit(r)));
 assert(admit({count:3,ids:[7,7,9,PAD,PAD,PAD,PAD,PAD]}));
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b),report=[];
 let weightLeak=0,zeroWithPadding=0,zero=0,comparisons=0;
 for(let m=0;m<modes.length;m++){
  const r={mode:modes[m],count:0,identity:0,weight:0,sum:0,material:0,any:0};
  for(let t=0;t<3;t++)for(let i=0;i<64;i++){
   const a=reference(m,t,i),b=reference(0,t,i);
   assert.deepEqual(a,oracle(m,t,i));comparisons++;
   r.count+=Number(a.n!==b.n);r.identity+=Number(!eq(a.ids,b.ids));r.weight+=Number(!eq(a.used,b.used));r.sum+=Number(a.den!==b.den);r.material+=Number(!eq(a.rgb,b.rgb));r.any+=Number(!eq(a,b));
   if(m===0){const raw=weights(t,(i%8)>>1,(Math.floor(i/8))>>1);assert(a.used.slice(records[t].count).every(v=>v===0));if(raw.slice(records[t].count).some(v=>v!==0))weightLeak++;if(a.den===0){zero++;if(raw.slice(records[t].count).some(v=>v!==0))zeroWithPadding++;}assert(a.ids.slice(records[t].count).every(v=>v===PAD));}
  }
  report.push(r);
 }
 assert(report[0].any===0&&report[7].any===0);assert(report.slice(1,7).every(r=>r.any>0&&r.material>0));assert(weightLeak>0&&zeroWithPadding>0);
 return {admitted:records.length,rejected:bad.length,comparisons,zero,zeroWithPadding,weightLeak,report,total:report.reduce((a,r)=>a+r.any,0)};
}
const result=test(require("node:assert/strict"));
if(result.comparisons!==1536||result.total!==856||result.weightLeak!==120||result.zeroWithPadding!==8||result.zero!==24||result.rejected!==9||result.report.map(x=>x.any).join("/")!=="0/128/128/192/192/192/24/0")throw Error("receipt drift");
console.log(JSON.stringify(result,null,2));
```

## Next GPU step (not yet implemented)

Reuse the isolated authored image/descriptor machinery, not protected inputs. Three records of two uvec4 IDs plus a separate std140 uvec4 count record (validate layout and counts on host). Keep the current exact-binary comparator's workflow and source unchanged. Use bounded 12-layer RGBA8_UINT array, two authored weight images per terrain or an explicit indexed array, 192 positions per case, explicit fetch, and output active count, IDs, used weights, denominator and diagnostic RGB. Before sampling, gate on active prefix, validate active indices, replace deliberate test poison safely, never sample PAD. Include guarded raw texture transfers, output guard words, exact readback and restored baseline. Do not assert exact GPU numbers until actual compiled and executed guest logs pass. Compare against the retained table, not merely a PASS marker. When current queued work has a result, select next actual test or investigate measured failure; no native ARM64 search or XAPK.
