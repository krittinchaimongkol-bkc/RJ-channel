// node render.js <template.html>   (run inside a video dir containing timeline.json)
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{
 const tl=JSON.parse(fs.readFileSync('timeline.json'));
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 await p.goto('file://'+process.argv[2]);await p.evaluate(()=>document.fonts.ready);
 await p.evaluate(([t,s,g])=>setMeta(t,s,'base',g),[tl.meta.theme||'',tl.meta.source||'',tl.meta.tag||'']);
 await p.screenshot({path:'base.png'});
 await p.evaluate(([t,s,g])=>setMeta(t,s,'ov',g),[tl.meta.theme||'',tl.meta.source||'',tl.meta.tag||'']);
 fs.mkdirSync('frames',{recursive:true});let list='';
 for(const [i,f] of tl.frames.entries()){
  await p.evaluate(([c,s,pr,st,m,cr])=>render(c,s,pr,st,m,cr),[tl.scenes[f.scene].card,f.sub,(f.start+f.dur)/tl.total,f.step,tl.modes[f.scene],tl.credits[f.scene]]);
  await p.evaluate(()=>document.fonts.ready);
  const prev=tl.frames[i-1];
  const newScene=!prev||prev.scene!==f.scene, newSub=newScene||prev.sub!==f.sub;
  const P=[0.25,0.5,0.7,0.85,0.95];let hold=f.dur;
  if(newSub&&f.dur>0.4){
   for(const [k,pp] of P.entries()){
    await p.evaluate(([pp,ns])=>anim(pp,ns),[pp,newScene]);
    const fa=`frames/f${String(i).padStart(3,'0')}_${k}.png`;await p.screenshot({path:fa,omitBackground:true});
    list+=`file '${fa}'\nduration 0.0333\n`;hold-=1/30;
   }
   await p.evaluate(()=>anim(1,true));
  }
  const fn=`frames/f${String(i).padStart(3,'0')}.png`;await p.screenshot({path:fn,omitBackground:true});
  list+=`file '${fn}'\nduration ${hold.toFixed(3)}\n`;
 }
 list+=`file 'frames/f${String(tl.frames.length-1).padStart(3,'0')}.png'\n`;
 fs.writeFileSync('frames.txt',list);await b.close();
})();
