// Authored constant-color BC3 diagnostic oracle. Not an actual Unity or Vulkan test.
function expand565(word){const r=(word>>>11)&31,g=(word>>>5)&63,b=word&31;return [(r<<3)|(r>>>2),(g<<2)|(g>>>4),(b<<3)|(b>>>2)];}
function srgbToLinear(s){return s<=0.04045?s/12.92:((s+0.055)/1.055)**2.4;}
function solidBlock(word,alpha=255){if(!Number.isInteger(word)||word<0||word>65535||!Number.isInteger(alpha)||alpha<0||alpha>255)throw Error("range");return [alpha,alpha,0,0,0,0,0,0,word&255,word>>>8,word&255,word>>>8,0,0,0,0];}
function oracle(block){if(block.length!==16||block[0]!==block[1]||block.slice(2,8).some(x=>x!==0)||block[8]!==block[10]||block[9]!==block[11]||block.slice(12).some(x=>x!==0))throw Error("not_solid_bc3_fixture");const rgb=expand565(block[8]|(block[9]<<8)).map(x=>x/255),alpha=block[0]/255;return {unorm:[...rgb,alpha],srgb:[...rgb.map(srgbToLinear),alpha]};}
function classify(observed,expected,tol=0.008){if(!Array.isArray(observed)||observed.length!==4||observed.some(x=>!Number.isFinite(x))||!Number.isFinite(tol)||tol<=0||tol>0.02)throw Error("sample_shape");let a=["unorm","srgb"].filter(k=>observed.every((v,i)=>Math.abs(v-expected[k][i])<=tol));return a.length===1?a[0]:"inconclusive";}
const fixtures=[
  {
    "block_hex": "80800000000000000842084200000000",
    "expected": {
      "unorm": [
        0.25882352941176473,
        0.2549019607843137,
        0.25882352941176473,
        0.5019607843137255
      ],
      "srgb": [
        0.05448027644244237,
        0.052860647023180246,
        0.05448027644244237,
        0.5019607843137255
      ]
    },
    "min_rgb_separation": 0.20204131376113346
  },
  {
    "block_hex": "94940000000000001084108400000000",
    "expected": {
      "unorm": [
        0.5176470588235295,
        0.5098039215686274,
        0.5176470588235295,
        0.5803921568627451
      ],
      "srgb": [
        0.23074004852434915,
        0.2232279573168085,
        0.23074004852434915,
        0.5803921568627451
      ]
    },
    "min_rgb_separation": 0.2865759642518189
  },
  {
    "block_hex": "a8a800000000000018c618c600000000",
    "expected": {
      "unorm": [
        0.7764705882352941,
        0.7647058823529411,
        0.7764705882352941,
        0.6588235294117647
      ],
      "srgb": [
        0.5647115057049292,
        0.5457244613701866,
        0.5647115057049292,
        0.6588235294117647
      ]
    },
    "min_rgb_separation": 0.2117590825303649
  },
  {
    "block_hex": "bcbc000000000000ef7bef7b00000000",
    "expected": {
      "unorm": [
        0.4823529411764706,
        0.49019607843137253,
        0.4823529411764706,
        0.7372549019607844
      ],
      "srgb": [
        0.19806931955994886,
        0.20507873639031693,
        0.19806931955994886,
        0.7372549019607844
      ]
    },
    "min_rgb_separation": 0.28428362161652176
  },
  {
    "block_hex": "d0d0000000000000e739e73900000000",
    "expected": {
      "unorm": [
        0.2235294117647059,
        0.23529411764705882,
        0.2235294117647059,
        0.8156862745098039
      ],
      "srgb": [
        0.04091519690685319,
        0.04518620438567554,
        0.04091519690685319,
        0.8156862745098039
      ]
    },
    "min_rgb_separation": 0.1826142148578527
  },
  {
    "block_hex": "e4e400000000000014a514a500000000",
    "expected": {
      "unorm": [
        0.6470588235294118,
        0.6352941176470588,
        0.6470588235294118,
        0.8941176470588236
      ],
      "srgb": [
        0.3762621229909065,
        0.3613067797835095,
        0.3762621229909065,
        0.8941176470588236
      ]
    },
    "min_rgb_separation": 0.2707967005385053
  }
];
export {expand565,srgbToLinear,solidBlock,oracle,classify,fixtures};
