"""Direct replay of Grass 854, byte-pinned to Android run 50479772791."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from UnityPy.files import SerializedFile
from UnityPy.streams import EndianBinaryReader
from scripts import gt_p05_top_weighted_residual_native_routes as native
from scripts import gt_grass_original_name as tested
from scripts.gt_p05_top_varying_unity_witness import renamed, PINNED

need=native.need
sha=tested.sha
ORIGINAL="f7e0976a8b812a5ecf4007e1a53da14e97b7d39c6a350a65db47bcb3065c00db"
ANDROID="3ebf1d9a9741046feb8407863c9c8311e4387db1f22ba8be53ec903b139e6884"


def replay(data):
    with (data/"resources.assets").open("rb") as stream:
        obj=SerializedFile(EndianBinaryReader(stream)).objects[854]
        need(obj.type.name=="Shader" and sha(obj.get_raw_data())==ORIGINAL,"grass_owner")
        tree=obj.read_typetree()
    parsed=tree["m_ParsedForm"]
    need(parsed["m_Name"]=="Grass","grass_source_identity")
    with tempfile.TemporaryDirectory(prefix="grass-direct-") as tmp:
        root=Path(tmp)
        private=root/"translation"
        report=native.named.base.translate_tree(tree,private)
        need(report["all_original_stages_roundtrip_valid"] and report["source_unique_programs"]==36,"grass_translation")
        full=native.named.extend(tree,private,report)
        need(full["completed_phases"]==list(native.named.PHASES),"grass_named_stages")
        shaders,request=native.compose(private)
        req=json.dumps(request,sort_keys=True,separators=(",",":")).encode()
        need(sha(req)==tested.REQUEST and sha(shaders[1])=="8bad5496554042ee83a14d59baadfc0fb74c4d5159c60d7167d67bd5a64374e5","grass_baseline")
        names=parsed["m_KeywordNames"]
        routes=request["passes"][0]["routes"]
        affected={tuple(routes[i]["keywords"]) for i in (2,5)}
        seen=set()
        original=native.route_body
        def pinned(folder,records,vs,fs,vi,fi):
            body=original(folder,records,vs,fs,vi,fi)
            key=tuple(sorted(native.orphan.keywords(vs,names)))
            if records[vi]["pass"]!=0 or key not in affected: return body
            # Retain original vk::location only on the two proven mismatch routes.
            with patch.object(native.sl,"unity_varying_semantics",side_effect=lambda text:text):
                fixed=original(folder,records,vs,fs,vi,fi)
            need(key not in seen and fixed!=body and native.sl.unity_varying_semantics(fixed)==body,"grass_location_delta")
            seen.add(key)
            return fixed
        with patch.object(native,"route_body",side_effect=pinned):
            corrected,request2=native.compose(private)
        need(seen==affected and request2==request,"grass_routes_changed")
        clone=renamed(corrected[1].decode(),native.NAMES[1],PINNED)
        (root/"GTPinned.shader").write_bytes(clone.encode())
        (root/"GTNativeRequests.json").write_bytes(req)
        raw,keys=tested.replay(root)
        need(sha(raw)==ANDROID,"grass_android_drift")
        print("GRASS_DIRECT_ANDROID_MATCH",sha(raw),sum(map(len,keys)),flush=True)
        return raw


if __name__=="__main__":
    replay(Path(sys.argv[1]))
