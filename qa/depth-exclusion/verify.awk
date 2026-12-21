# Accept duplicate logcat snapshots only when all measurements agree.
$1=="RAFT_EXCLUDE_FAIL" { bad=1 }
$0=="RAFT_EXCLUDE_PASS vulkan linear" { passed=1 }
$1=="RAFT_EXCLUDE_RGB" {
    if (NF!=5 || $2!~/^[1-8]$/ || $3!~/^[0-9]+$/ || $4!="0" || $5!="0") bad=1
    if ($2==1 || $2==3 || $2==5) {
        if ($3<=0 || (coverage && $3!=coverage)) bad=1
        coverage=$3
    } else if ($3!=0) bad=1
    seen[$2]=1
}
END {
    for (i=1;i<=8;i++) if (!(i in seen)) bad=1
    exit (bad || !passed || !coverage)
}
