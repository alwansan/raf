 // CPU projection observation; signed viewport winding is not an
 // assertion of Vulkan front face, shader clip, depth or actual LOD.
 static RankVisibilityView RankProject(Mesh mesh,MeshRenderer rend,Camera cam,GameObject[] roots,int view){
   var r=new RankVisibilityView{view=view,bounds_intersects=GeometryUtility.TestPlanesAABB(GeometryUtility.CalculateFrustumPlanes(cam),rend.bounds),
     shadow_only=rend.shadowCastingMode==ShadowCastingMode.ShadowsOnly,force_off=rend.forceRenderingOff,
     property_block=rend.HasPropertyBlock(),camera_occlusion=cam.useOcclusionCulling};
   foreach(var go in roots)foreach(var lod in go.GetComponentsInChildren<LODGroup>(true)){
     var levels=lod.GetLODs();
     for(int i=0;i<levels.Length;i++)if(levels[i].renderers.Contains(rend)){
       r.lod_memberships++;if(lod.enabled&&lod.gameObject.activeInHierarchy)r.lod_enabled_memberships++;if(i==0)r.lod_level0_memberships++;
     }
   }
   Need(mesh.GetTopology(0)==MeshTopology.Triangles);
   using(var data=Mesh.AcquireReadOnlyMeshData(mesh)){
     var d=data[0];int n=d.GetSubMesh(0).indexCount;
     Need(d.vertexCount>0&&d.vertexCount<=2000000&&n>0&&n%3==0&&n<=6000000);
     using(var vertices=new NativeArray<Vector3>(d.vertexCount,Allocator.Temp))
     using(var indices=new NativeArray<int>(n,Allocator.Temp)){
       d.GetVertices(vertices);d.GetIndices(indices,0,true);
       var points=new Vector3[d.vertexCount];
       for(int i=0;i<points.Length;i++){
         points[i]=cam.WorldToViewportPoint(rend.transform.TransformPoint(vertices[i]));
         var p=points[i];Need(!Single.IsNaN(p.x)&&!Single.IsInfinity(p.x)&&!Single.IsNaN(p.y)&&!Single.IsInfinity(p.y)&&!Single.IsNaN(p.z)&&!Single.IsInfinity(p.z));
       }
       r.triangles=n/3;
       for(int i=0;i<n;i+=3){
         int a=indices[i],b=indices[i+1],c=indices[i+2];Need(a>=0&&a<points.Length&&b>=0&&b<points.Length&&c>=0&&c<points.Length);
         var x=points[a];var y=points[b];var z=points[c];
         if(Mathf.Max(x.x,Mathf.Max(y.x,z.x))<0||Mathf.Min(x.x,Mathf.Min(y.x,z.x))>1||
            Mathf.Max(x.y,Mathf.Max(y.y,z.y))<0||Mathf.Min(x.y,Mathf.Min(y.y,z.y))>1||
            Mathf.Max(x.z,Mathf.Max(y.z,z.z))<cam.nearClipPlane||Mathf.Min(x.z,Mathf.Min(y.z,z.z))>cam.farClipPlane)continue;
         r.projected_candidates++;
         double area=((double)y.x-x.x)*((double)z.y-x.y)-((double)y.y-x.y)*((double)z.x-x.x);
         if(area>1e-9)r.positive_winding++;else if(area< -1e-9)r.negative_winding++;else r.degenerate_projection++;
       }
     }
   }
   return r;
 }
