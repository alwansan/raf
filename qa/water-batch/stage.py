"""Stage only shader bytes previously verified by private source runs."""
from pathlib import Path
import hashlib, subprocess, sys, os
PINS={
    "857": "2857b3eec21b4999c76563653d89db562f6335305a96bc016ea0b156b45faf9c",
    "859": "ca6ccff30ac3f977ace5d07b7fe76e0a1e39cb126ed461ae1e8386f5f490638e",
    "860": "3529c65cf64351aa04781666a924589ea8a65aee43ded6d12bc3a3e7734d2cd4",
    "869": "9f7592970c16a9ca386cb2cdc7a746ea53336291dce106a297897d8d0a8be0b5",
    "872": "019c11b6b5b6395e7e138282d967df9faf6b8429c4bdde867a48430c0d7200b1",
    "881": "2daa7514d16bab302f2d93ecf9696ca93754fc5c58eb4dcb3fa43bd28e60005d",
    "882": "86d0ac35efbfb15efba3ef186960d557482cbc649655f110894ed414fae95bea",
    "892": "896715639afceba71da807914a218b046919eb7f2437e120c75492c87029b252",
    "897": "e67798e5ebdaaccddd77c0579eff9f0c9cae35cd2860b32c8e90da7022dca634",
    "898": "be7df9e65db4109ed008e27983a922a048067a201c43771ca79853afef8bcacb",
    "2408": "44b7563b1de5721add8166d44f5806b073465239e11c7a646b9226f8fbb35b97",
    "2413": "243b09aeaed320531b49e881494dd37c79b9df46a315a34b46a9ca37698eed47",
    "2418": "f1f91741d679ad0731bec306d45f5f4e754daca7e9f6e895f99f70da54911ff2",
    "2423": "ab4e2f6ed5ed47bf7d1fdd7d703a90ee7e4d30ca6ac32702f64ce22f3e522092",
    "2425": "0b12995a85141f6f38c0b2493eb84ef95ac50e6e070bcf5ae35964bae99881bd",
    "2428": "a134e9c8a507457ae65b251a391d3d37b582c8924ce5841a734f12b1c88cbb85",
    "2431": "68a41e11463ee18ffb88a1b0d34256a7f5a10ca539ec7ce88a2b240656c726df",
    "2435": "f73a4c1cb14854eba49dbb48fc416af08deeed059f6937a3a323493ff1cb54be",
    "2437": "f290b9159261c098e83447e037792d013a02c2b9b73a120b36f66af316fe2065",
    "2446": "14834e7e04d48e36bc3ba7fef6d597cc3f0dd477e9e6747f90f4896414ec6549",
    "2449": "082027a5de24c7674c499f54891cb78e04ee1d3a83aa7d87493415efde193a6f",
    "2450": "3dc3e2a458171f25b27fde85254ee53e0719bbab9237453c04dbd5942f2e6acc"
}
out=Path('tiny/Assets/Water')
out.mkdir()
for ident,digest in PINS.items():
    surface=ident in ('2408','2428')
    module='water-surface' if surface else 'water-detail'
    owner='sharedassets0.assets' if int(ident)>2000 else 'resources.assets'
    work=Path(os.environ['RUNNER_TEMP'])/('verified-water-'+ident)
    subprocess.run([sys.executable,'-B','qa/'+module+'/recover.py','owners/'+owner,work,ident],
                   check=True,env=dict(os.environ,PYTHONPATH='.'))
    data=(work/('Surface.shader' if surface else 'Detail.shader')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError('water shader byte drift '+ident)
    (out/('D'+ident+'.shader')).write_bytes(data)
