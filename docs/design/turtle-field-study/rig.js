const names = ['Garden turtle','Ambervault','Jadestream'];
const clamp = x => Math.max(0, Math.min(1,x));
const smooth = x => (x=clamp(x), x*x*(3-2*x));
const pi = Math.PI;
const profile = [{}, {w:78,h:43,leg:7,reach:40}, {w:86,h:32,leg:5.5,reach:45}];
const images = new Map();
const parts = ['', '-front', '-quarter', '-quarter-rim', '-face', '-face-quarter', '-face-front', '-fore', '-hind'];
const ready = Promise.all(['amber','jade'].flatMap(key=>parts.map(async part=>{
  const im=new Image();im.src=key+part+'.webp';await im.decode();images.set(key+part,im);
})));
function studyPose(t,kind=1){
  const ramp=(a,b)=>smooth((t-a)/(b-a));
  const restAngle=kind?pi/2:0;
  const angle=pi*(ramp(2.4,4.6)-ramp(8.6,10.55))+restAngle*(1-ramp(.35,1.7)+ramp(10.55,11.7));
  const activity=kind?ramp(.35,.9)*(1-ramp(11.2,11.8)):1;
  return {angle, stride:t*1.45,
    walk:activity*(1-ramp(4.6,5.1)+ramp(8.4,9)), reach:ramp(4.8,5.45)-ramp(5.6,5.95),
    tuck:ramp(5.8,6.48)-ramp(7.3,8.15), blink:Math.sin(pi*ramp(7.84,8.2)),
    travel:activity*(-3+6*ramp(0,2.4)-6*ramp(4,5)+6*ramp(10.6,12))};
}
const hideDuration=8;
function hideAndPeek(t){
  const ease=(a,b)=>smooth((t-a)/(b-a));
  const turn=ease(.4,1.4)-ease(2.2,2.85);
  const hide=ease(2.85,3.35)-ease(5.7,6.5);
  const peek=ease(4.45,4.8)-ease(5.05,5.32);
  const turnBack=ease(6.1,6.6)-ease(7.25,7.95);
  const walk=ease(.4,.9)-ease(2.25,2.8)+ease(6.2,6.65)-ease(7.45,7.95);
  return {angle:pi/2-.98*turn+.98*turnBack,stride:t*1.9,walk,
    travel:0, lane:ease(.7,2.35)-ease(6.45,7.75),
    reach:peek*.6,tuck:hide*(1-.78*peek),hide,
    wiggle:Math.sin((t-3.6)*14)*(ease(3.55,3.8)-ease(4.06,4.36)),
    blink:0};
}
function path(c,d,fill,stroke,width=.7){
  const p=new Path2D(d);
  if(fill){c.fillStyle=fill;c.fill(p)}
  if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke(p)}
}
function oval(c,x,y,rx,ry,color){
  if(rx<=0||ry<=0)return;
  c.fillStyle=color;c.beginPath();c.ellipse(x,y,rx,ry,0,0,pi*2);c.fill();
}
// Use the painted profile, three-quarter and chest-on views at their registered angles.
function portrait(c, key, parts, yaw, x, y, width, height) {
  const stage=yaw*4/pi;
  const index=Math.min(1,Math.floor(stage));
  const mix=smooth((stage-index-.3)/.4);
  const paint=i=>c.drawImage(images.get(key+parts[i]),x,y,width,height);
  if(mix<1)paint(index);
  if(mix>0){c.save();c.globalAlpha*=mix;paint(index+1);c.restore()}
}
function drawCandidate(canvas,kind,p){
  const c=canvas.getContext('2d'), jade=kind===2, key=jade?'jade':'amber', spec=profile[kind];
  c.setTransform(canvas.width/120,0,0,canvas.height/140,0,0);c.clearRect(0,0,120,140);
  const side=Math.cos(p.angle), front=Math.sin(p.angle), yaw=Math.acos(Math.abs(side));
  const cycle=p.stride*(jade?.91:.73), phase=2*pi*cycle;
  // Keep the extended beak inside the shared study frame on either side.
  const reach=(jade?57:55)+5*p.reach;
  const cx=Math.max(2-side*reach,Math.min(118-side*reach,58+2*front+p.travel));
  const hide=p.hide??0;
  const footLine=119.75;
  const weight=Math.sin(phase-.85)*p.walk, sway=weight*(jade?.85:1.3);
  const base=109+.7*Math.cos(phase-.7)*p.walk+1.35*p.tuck+8*hide;
  const shellWidth=Math.hypot((jade?80:78)*side,(jade?54:61)*front);
  oval(c,cx,121,33-6*front,2.1,'rgba(58,64,42,.14)');
  const feet=[];
  for(const fore of [-1,1]) for(const near of [-1,1]){
    const z=near*side+fore*front;
    const step=(cycle+(fore*near>0?.5:0)+(fore>0?.12:0))%1;
    const lift=step>.63?Math.sin(pi*(step-.63)/.37):0;
    const slide=step<.63?3-6*step/.63:-3+6*smooth((step-.63)/.37);
    feet.push({fore,z,x:cx+fore*(jade?24:22)*side-near*18*front+slide*p.walk*side,
      y:footLine-(1-z)*1.65-lift*4*p.walk, lift, near});
  }
  feet.sort((a,b)=>a.z-b.z);
  function drawFoot(f){
    if(hide===1)return;
    const rear=clamp((1-f.z)/2);
    const width=(jade?15:18)*(1-.17*rear),height=(jade?21:24)*(1-.15*rear);
    const profileDirection=side<0?-1:1;
    const turn=profileDirection===-f.near?0:smooth((front-.55)/.35);
    const leg=images.get(key+(f.fore>0?'-fore':'-hind'));
    function paint(direction,opacity){
      if(opacity<=0)return;
      c.save();c.translate(cx+(f.x-cx)*(1-.48*hide),f.y-16*hide);c.scale(direction,1);
      c.globalAlpha=opacity*(1-smooth((hide-.72)/.28));c.rotate(f.lift*.17*p.walk);
      c.drawImage(leg,-width*.48,-height,width,height);c.restore();
    }
    paint(profileDirection,1-turn);
    paint(-f.near,turn);
  }
  feet.filter(f=>f.z<0).forEach(drawFoot);
  c.save();c.translate(cx+sway,base);
  c.globalAlpha=1-hide;c.translate(0,-9*hide);
  const belly=c.createLinearGradient(0,-5,0,7);
  belly.addColorStop(0,'#48432e');belly.addColorStop(.55,jade?'#747653':'#8c784c');belly.addColorStop(1,jade?'#b3af76':'#bfab74');
  oval(c,0,-1,shellWidth*.38,6.4,belly);
  c.save();c.beginPath();c.ellipse(0,-1,shellWidth*.38,6.4,0,0,2*pi);c.clip();
  c.globalAlpha*=.42;
  c.drawImage(images.get(key+'-hind'),0,images.get(key+'-hind').height*.25,
    images.get(key+'-hind').width*.75,images.get(key+'-hind').height*.23,-shellWidth*.39,-7,shellWidth*.78,15);
  c.restore();c.restore();
  feet.filter(f=>f.z>=0).forEach(drawFoot);
  c.save();c.translate(cx+sway,base);
  c.save();c.scale((side||.001)*(1-.7*hide),1);c.globalAlpha=1-hide;
  const tail=c.createLinearGradient(0,-9,0,1);
  tail.addColorStop(0,jade?'#9bb78c':'#b7af72');tail.addColorStop(1,'#596e48');
  path(c,`M-26 -12 Q-35 -4 -${jade?48:44} -5 Q-41 1 -27 1Z`,tail,'#61714a',.6);c.restore();
  const headAngle=p.gaze??Math.min(pi,Math.max(0,p.angle+.16*Math.sin(2*p.angle)));
  const facing=Math.cos(headAngle),headFront=Math.sin(headAngle);
  const headWidth=(jade?49:43)-(jade?23:17)*headFront;
  const headHeight=(jade?32:36)-6*headFront;
  const nose=side*((jade?57:55)+5*p.reach-(jade?37:34)*p.tuck-16*headFront);
  const top=-headHeight-1+8*headFront-4*Math.sin(2*yaw)+10*p.tuck-4*p.reach-.6*weight;
  function head(){
    if(p.hide && p.tuck>=.999)return;
    c.save();c.translate(nose,top-8*hide);c.scale(facing<0?-1:1,1);
    const x=-headWidth*(1-.5*headFront);
    portrait(c,key,faceParts,Math.acos(Math.abs(facing)),x,0,headWidth,headHeight);
    if(p.blink>.05 && headFront<.2)blinkEye(c,key,x,headWidth,headHeight,p.blink);
    c.restore();
  }
  function shell(poses){
    c.save();c.scale(side<0?-1:1,1);c.rotate((jade?.014:.021)*weight+.085*(p.wiggle??0));
    portrait(c,key,poses,yaw,-shellWidth/2,-spec.h,shellWidth,spec.h);c.restore();
  }
  // The dark socket sits behind the neck; the painted lip occludes it.
  if(yaw>.22 && yaw<1.36)shell(shellParts);
  head();
  shell(rimParts);
  if(front>.55){
    c.save();c.globalAlpha=smooth((front-.55)/.32)*(1-smooth(p.tuck));head();c.restore();
  }
  c.restore();
}
const faceParts=['-face','-face-quarter','-face-front'];
const shellParts=['','-quarter','-front'];
const rimParts=['','-quarter-rim','-front'];
function blinkEye(c,key,x,width,height,amount){
  const jade=key==='jade', ex=x+width*(jade?.777:.786), ey=height*(jade?.135:.15);
  c.save();c.globalAlpha*=Math.min(1,amount*1.3);
  oval(c,ex,ey,width*.056,height*.067*amount,jade?'#9aab67':'#b89c46');
  c.strokeStyle=jade?'#49583a':'#6e571f';c.lineWidth=.55;
  c.beginPath();c.moveTo(ex-width*.049,ey);c.quadraticCurveTo(ex,ey+1.2*amount,ex+width*.048,ey-.25);c.stroke();c.restore();
}
