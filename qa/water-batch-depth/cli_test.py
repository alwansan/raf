"""Prove the private CLI accepts the complete pair without changing legacy modes."""
import os
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from scripts import water_detail_trial as trial

with TemporaryDirectory() as temp, patch.dict(os.environ, RUNNER_TEMP=temp):
    (Path(temp)/'private-export-lineage.json').write_text('{}')
    for args, batch, depth in (([],False,False),(['--batch'],True,False),
                               (['--depth-batch'],False,True)):
        with patch.object(trial,'recover') as recover, patch.object(trial,'install') as install:
            trial.main(args)
            assert recover.call_count == install.call_count == 1
            assert recover.call_args.kwargs == install.call_args.kwargs == dict(batch=batch,depth_batch=depth)
            assert install.call_args.args[2] is recover.return_value
    for bad in (['--depth'],['--batch','--depth-batch']):
        try:
            trial.main(bad)
        except ValueError:
            continue
        raise AssertionError('accepted invalid water mode')
    assert set(trial.DEPTH_BATCH)-set(trial.BATCH)=={862,893}
    assert sum(v[1] for v in trial.DEPTH_BATCH.values())==52
    print('RAFT_WATER_CLI_PASS')
