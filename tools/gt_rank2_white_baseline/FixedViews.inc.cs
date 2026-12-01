       var lv=lod.GetLODs();int target=lc.target_level;
       Need(target==1&&target<lv.Length&&oldMaxLod<=target-1);
       float scale=RankLodScale(lod);
       float targetSize=scale/(2*RankBandHeight(lv,target));
       Need(targetSize>.0001f&&targetSize<1e7f);
       Vector3[] dirs={new Vector3(1,1,-2),new Vector3(-2,1,1)};
       r.forward_path=true;
       for(int v=0;v<2;v++){
         cam.transform.position=bound.center+dirs[v].normalized*(rad*3+1);
         cam.transform.LookAt(bound.center,Vector3.up);
         cam.orthographicSize=targetSize;
         var projection=RankProject(mesh,rend,cam,roots,v);r.visibility.Add(projection);
         r.lod_views.Add(new RankLodView{view=v,estimated_level=RankEstimatedLevel(lv,scale/(2*cam.orthographicSize)),
           frustum_contains_candidates=projection.projected_candidates>0&&projection.bounds_intersects,
           target_level_allowed_by_quality=QualitySettings.maximumLODLevel<=target,natural_group_enabled=lod.enabled&&lod.gameObject.activeInHierarchy});
         // Commit the actual camera matrices and diagnostic light/context.
         var values=new List<int>();
         foreach(var matrix in new[]{cam.worldToCameraMatrix,cam.projectionMatrix,sun.transform.localToWorldMatrix})
           for(int y=0;y<4;y++)for(int x=0;x<4;x++)values.Add(Bits(matrix[y,x]));
         foreach(float f in new[]{cam.orthographicSize,cam.nearClipPlane,cam.farClipPlane,cam.aspect,
           sun.intensity,sun.color.r,sun.color.g,sun.color.b,QualitySettings.lodBias,
           RenderSettings.ambientLight.r,RenderSettings.ambientLight.g,RenderSettings.ambientLight.b,
           RenderSettings.reflectionIntensity,cam.backgroundColor.r,cam.backgroundColor.g,cam.backgroundColor.b,cam.backgroundColor.a})
           values.Add(Bits(f));
         values.AddRange(new[]{cam.cullingMask,sun.cullingMask,QualitySettings.maximumLODLevel,QualitySettings.pixelLightCount,
           (int)cam.renderingPath,(int)RenderSettings.ambientMode,(int)sun.shadows,(int)sun.renderMode,rt.width,rt.height});
         var context=new byte[values.Count*4];Buffer.BlockCopy(values.ToArray(),0,context,0,context.Length);
         r.context_sha.Add(Sha(context));
         Need(rend.enabled&&rend.gameObject.activeInHierarchy&&RankCheckLod(lod,rend,sb.guid,lc));
         rend.enabled=false;RSceneCapture(cam,rt,priv,r,v,"clear");rend.enabled=true;
         Need(RSceneLinks(rend,mf,mesh,mat,cfg,sh,native));
         RSceneCapture(cam,rt,priv,r,v,"source");RSceneCapture(cam,rt,priv,r,v,"repeat");
         r.links_unassigned&=RSceneLinks(rend,mf,mesh,mat,cfg,sh,native);
         r.forward_path&=cam.actualRenderingPath==RenderingPath.Forward;
       }
