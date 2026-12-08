"""Extend authenticated integrated core/template layer with bounded metadata only."""
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
def once(a,b):
    global s
    if s.count(a)!=1:raise ValueError("template_generation_anchor")
    s=s.replace(a,b,1)
once("void tpl_capture9(){","std::string meta_report_locked();\nextern bool meta_active,meta_bad;\nvoid tpl_capture9(){")
once("#include <vector>","#include <vector>\n#include <utility>")
once("#define TPL_GET(index,handle,api)",inc+"\n"+"#define TPL_GET(index,handle,api)")
once("devices[key(*out)]=d;census_start();","devices[key(*out)]=d;census_start();meta_start();")
once("census_finish();tpl_finish();if(next)next(h,a);","census_finish();tpl_finish();meta_finish();if(next)next(h,a);")
once("if(census_result==VK_SUCCESS)hit(DSL_CREATE_OK);return census_result;","if(census_result==VK_SUCCESS){hit(DSL_CREATE_OK);meta_dsl(i,*out);}return census_result;")
once("hit(DSL_DESTROY);\n    census_next(h,x,a);","hit(DSL_DESTROY);\n    census_next(h,x,a);meta_dsl_drop(x);")
once("if(census_result==VK_SUCCESS)hit(POOL_CREATE_OK);return census_result;","if(census_result==VK_SUCCESS){hit(POOL_CREATE_OK);meta_pool(*out);}return census_result;")
once("hit(POOL_DESTROY);\n    census_next(h,p,a);","hit(POOL_DESTROY);\n    census_next(h,p,a);meta_pool_clear(p,true);")
once("if(census_result==VK_SUCCESS)hit(POOL_RESET_OK);return census_result;","if(census_result==VK_SUCCESS){hit(POOL_RESET_OK);meta_pool_clear(p,false);}return census_result;")
once("if(census_result==VK_SUCCESS)hit(SET_ALLOC_OK);return census_result;","if(census_result==VK_SUCCESS){hit(SET_ALLOC_OK);meta_alloc(i,out);}return census_result;")
once("if(census_result==VK_SUCCESS)hit(SET_FREE_OK);return census_result;","if(census_result==VK_SUCCESS){hit(SET_FREE_OK);meta_free(p,n,s);}return census_result;")
once("tpl_exit(index,r==VK_SUCCESS);return r;","meta_exit(index,r==VK_SUCCESS,[&]{if(r==VK_SUCCESS)meta_template_create(index,i,*out);});return r;")
once("fn(h,s,t,p);tpl_exit(index,false);","fn(h,s,t,p);meta_exit(index,false,[&]{meta_template_update(index,s,t);});")
once("fn(h,t,a);tpl_exit(index,false);","fn(h,t,a);meta_exit(index,false,[&]{meta_template_destroy(index,t);});")
once("std::string tpl_report(){\n    std::lock_guard<std::mutex> l(tpl_mu);","std::string tpl_report_locked(){")
once("void tpl_finish(){","std::string tpl_report(){std::lock_guard<std::mutex> l(tpl_mu);return tpl_report_locked();}\nvoid tpl_finish(){")
once("auto s=tpl_report();\n        if(s.size()>8192||!exclusive_write(\"/github/workspace/gt-mip-import-private/api-life-template-capture9.tsv\",s.data(),s.size()))census_fail();","std::lock_guard<std::mutex> l(tpl_mu);auto s=tpl_report_locked();auto m=meta_report_locked();\n        if(!meta_active||meta_bad||s.size()>8192||m.size()>8192||!exclusive_write(\"/github/workspace/gt-mip-import-private/api-life-template-capture9.tsv\",s.data(),s.size())||!exclusive_write(\"/github/workspace/gt-mip-import-private/api-life-template-generation-capture9.tsv\",m.data(),m.size()))census_fail();")
Path(sys.argv[3]).write_text(s)
