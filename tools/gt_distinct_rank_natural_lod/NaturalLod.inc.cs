 [Serializable] public class RankLodLevel {
   public int height_bits,fade_bits;public string[] member_ids;
 }
 [Serializable] public class RankLodContract {
   public int target_level,size_bits,fade_mode;public int[] reference_bits;
   public bool animate_cross_fading;public float[] world;public RankLodLevel[] levels;
 }
 [Serializable] public class RankLodView {
   public int view,estimated_level;public bool frustum_contains_candidates,target_level_allowed_by_quality,natural_group_enabled;
 }
 static bool RankCheckLod(LODGroup group,MeshRenderer rend,string guid,RankLodContract lc){
   if(group==null||!group.enabled||!group.gameObject.activeInHierarchy||!RSceneWorld(group.transform.localToWorldMatrix,lc.world)
      ||Bits(group.size)!=lc.size_bits||(int)group.fadeMode!=lc.fade_mode||group.animateCrossFading!=lc.animate_cross_fading)return false;
   var point=group.localReferencePoint;
   if(lc.reference_bits.Length!=3||Bits(point.x)!=lc.reference_bits[0]||Bits(point.y)!=lc.reference_bits[1]||Bits(point.z)!=lc.reference_bits[2])return false;
   var levels=group.GetLODs();if(levels.Length!=lc.levels.Length||lc.target_level<=0||lc.target_level>=levels.Length)return false;
   for(int i=0;i<levels.Length;i++){
     var l=levels[i];var src=lc.levels[i];
     if(Bits(l.screenRelativeTransitionHeight)!=src.height_bits||Bits(l.fadeTransitionWidth)!=src.fade_bits||
       !l.renderers.Select(x=>RSceneId(x,guid)).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(src.member_ids)
       ||l.renderers.Contains(rend)!=(i==lc.target_level))return false;
   }
   return true;
 }
 static LODGroup RankFindLod(GameObject[] roots,MeshRenderer rend,string guid,RankLodContract lc){
   var group=roots.SelectMany(x=>x.GetComponentsInChildren<LODGroup>(true)).Single(x=>x.GetLODs().Any(l=>l.renderers.Contains(rend)));
   Need(RankCheckLod(group,rend,guid,lc));return group;
 }
 // Orthographic relative-height estimate using the observed group scale and
 // quality bias. The camera sweep is evidence of visible contribution, not
 // a readback of the engine's internal LOD selector.
 static float RankLodScale(LODGroup group){
   var s=group.transform.lossyScale;float v=group.size*Mathf.Max(Mathf.Abs(s.x),Mathf.Max(Mathf.Abs(s.y),Mathf.Abs(s.z)))*QualitySettings.lodBias;
   Need(v>0&&!Single.IsNaN(v)&&!Single.IsInfinity(v));return v;
 }
 static int RankEstimatedLevel(LOD[] levels,float relative){
   for(int i=0;i<levels.Length;i++)if(relative>=levels[i].screenRelativeTransitionHeight)return i;
   return -1;
 }
 static float RankBandHeight(LOD[] levels,int index){
   Need(index>=0&&index<levels.Length);
   float lo=levels[index].screenRelativeTransitionHeight;
   float hi=index==0?Mathf.Max(1.2f,lo+.2f):levels[index-1].screenRelativeTransitionHeight;
   float x=lo+(hi-lo)*.5f;Need(x>lo&&x<hi&&x>0);return x;
 }
