       var lv=lod.GetLODs();int target=lc.target_level;
       Need(target>0&&target<lv.Length&&oldMaxLod<=target-1);
       float scale=RankLodScale(lod);
       float nearSize=scale/(2*RankBandHeight(lv,target-1));
       float targetSize=scale/(2*RankBandHeight(lv,target));
       Need(nearSize>.0001f&&targetSize>nearSize&&targetSize<1e7f);
       float[] sizes={rad*1.25f,nearSize,targetSize,nearSize};
       Vector3[] dirs={new Vector3(1,1,-2),new Vector3(-2,1,1)};
       r.forward_path=true;
       for(int d=0;d<2;d++)for(int k=0;k<4;k++){
         int v=d*4+k;
         cam.transform.position=bound.center+dirs[d].normalized*(rad*3+1);cam.transform.LookAt(bound.center,Vector3.up);
         cam.orthographicSize=sizes[k];
         var projection=RankProject(mesh,rend,cam,roots,v);r.visibility.Add(projection);
         r.lod_views.Add(new RankLodView{view=v,estimated_level=RankEstimatedLevel(lv,scale/(2*cam.orthographicSize)),
           frustum_contains_candidates=projection.projected_candidates>0&&projection.bounds_intersects,
           target_level_allowed_by_quality=QualitySettings.maximumLODLevel<=target,natural_group_enabled=lod.enabled&&lod.gameObject.activeInHierarchy});
         Need(rend.enabled&&rend.gameObject.activeInHierarchy&&RankCheckLod(lod,rend,sb.guid,lc));
         rend.enabled=false;RSceneCapture(cam,rt,priv,r,v,"clear");rend.enabled=true;
         Need(RSceneLinks(rend,mf,mesh,mat,cfg,sh,native));
         RSceneCapture(cam,rt,priv,r,v,"source");RSceneCapture(cam,rt,priv,r,v,"repeat");
         r.links_unassigned&=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
         r.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
       }