// Рисунок сертификата: всё из точек, той же техникой, что ладонь на сайте.
// data.js (точки ладони и надпись бренда) скопирован с сайта: pages/home/handDots.ts и assets/brand/wordmark.ts.
const C64="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_";
const pts=[];for(let i=0;i<HAND.length;i+=3){const v=C64.indexOf(HAND[i])*4096+C64.indexOf(HAND[i+1])*64+C64.indexOf(HAND[i+2]);pts.push([(v>>9)/511,(v&511)/511,i/3>=HAND.length/3-430])}
let seed=7;const R=()=>(seed=seed*16807%2147483647)/2147483647;
const mix=(a,b,t)=>{const p=h=>[1,3,5].map(i=>parseInt(h.substr(i,2),16));const A=p(a),B=p(b);return'#'+A.map((v,i)=>Math.round(v+(B[i]-v)*t).toString(16).padStart(2,'0')).join('')};
const grad=(cs,t)=>{t=Math.max(0,Math.min(.9999,t))*(cs.length-1);const i=t|0;return mix(cs[i],cs[i+1],t-i)};
function wordmark(ink,leaf,bg){return `<svg class=wm viewBox="0 -4 593 327"><path fill="${ink}" d="${WM.letters.join('')}"/>${WM.leaves.map(l=>`<path fill="${leaf}" d="${l.d}"/><path d="${l.r}" stroke="${bg}" stroke-width="2.4" fill="none"/>`).join('')}</svg>`}
const W=1754,H=1240,PX=1064,PW=W-PX,PALM={x:1106,y:236,h:872};PALM.w=PALM.h*626/894;
const SEASON={
 qish:{bg:'#0c3b40',palm:['#f4fbfa','#a5dcd8','#35a09e'],leaf:'#a9dc52',ink:'#0f3a38'},
 bahor:{bg:'#173f33',palm:['#f3fbef','#a9dcb4','#4aa877'],leaf:'#c5e35a',ink:'#153d31'},
 yoz:{bg:'#0d4a30',palm:['#f6fbe6','#a8dba0','#46a866'],leaf:'#d3e84f',ink:'#0f4029'},
 kuz:{bg:'#3b2415',palm:['#fdf3e0','#f0cf95','#c98f4a'],leaf:'#b9c465',ink:'#3b2415'}};
function draw(g,name){
 const S=SEASON[name];
 const dot=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,7);g.fill()};
 // заливка фигуры точками: сетка со сдвигом и лёгкой дрожью
 const fill=(path,box,step,r,col,m)=>{g.save();if(m)g.transform(...m);const out=[];for(let y=box[1],k=0;y<box[3];y+=step*.87,k++)for(let x=box[0]+(k&1?step/2:0);x<box[2];x+=step){const a=x+(R()-.5)*step*.45,b=y+(R()-.5)*step*.45;if(inside(path,a,b))out.push([a,b])}for(const[a,b]of out)dot(a,b,r*(.8+R()*.4),typeof col=='function'?col(a,b):col);g.restore()};
 const probe=document.createElement('canvas').getContext('2d');const inside=(p,x,y)=>probe.isPointInPath(p,x,y);
 const at=(x,y,deg,s)=>{const a=deg*Math.PI/180;return[s*Math.cos(a),s*Math.sin(a),-s*Math.sin(a),s*Math.cos(a),x,y]};
 g.save();g.beginPath();g.rect(PX,0,PW,H);g.clip();g.fillStyle=S.bg;g.fillRect(PX,0,PW,H);
 const pick=a=>a[R()*a.length|0];
 const ground=(top,cols,step,r)=>{const p=new Path2D();p.moveTo(PX,H);for(let x=PX;x<=W;x+=6)p.lineTo(x,top(x));p.lineTo(W,H);fill(p,[PX,960,W,H+8],step,r,(x,y)=>grad(cols,(y-top(x))/(H-top(x))*.9+R()*.1))};
 const leafP=new Path2D('M0,-40 C22,-26 24,10 0,40 C-24,10 -22,-26 0,-40 Z');
 const maple=new Path2D('M0,-50 L8,-30 L22,-38 L18,-18 L38,-22 L30,-8 L46,2 L24,8 L28,24 L8,16 L4,46 L-4,46 L-8,16 L-28,24 L-24,8 L-46,2 L-30,-8 L-38,-22 L-18,-18 L-22,-38 L-8,-30 Z');
 const flower=(x,y,s,deg,cols)=>{for(let k=0;k<5;k++){const p=new Path2D('M0,0 C-15,-10 -14,-32 0,-36 C14,-32 15,-10 0,0 Z');fill(p,[-16,-38,16,0],5.4,2.3,(a,b)=>grad(cols,-b/36),at(x,y,deg+k*72,s))}for(let i=0;i<7;i++)dot(x+(R()-.5)*11*s,y+(R()-.5)*11*s,2*s,'#f6c343')};
 // даль
 if(name=='qish'){
  for(let i=0;i<230;i++){const y=R()*1100;dot(PX+R()*PW,y,1+R()*R()*3.4,`rgba(236,248,247,${.25+R()*.65})`)}
  const half=t=>{const k=Math.min(3,t*4|0),u=t*4-k;return .045*k+(k?.02:.004)+u*(.115+.03*k)};
  const fir=(X,h,base,near)=>{const top=base-h,st=5.2;const b=new Path2D();for(let i=0;i<=40;i++)b.lineTo(X+half(i/40.01)*h,top+i/40*h);for(let i=40;i>=0;i--)b.lineTo(X-half(i/40.01)*h,top+i/40*h);g.fillStyle=S.bg;g.fill(b);
   for(let y=top,n=0;y<base;y+=st,n++){const t=(y-top)/h,k=Math.min(3,t*4|0),u=t*4-k,hw=half(t)*h;for(let x=-hw+(n&1?st/2:0);x<hw;x+=st){const px=X+x+(R()-.5)*3,py=y+(R()-.5)*3+Math.abs(x)/h*16;const lie=hw-Math.abs(x)<st*(x<0?1.9:.9)||(k>0&&u<.26&&R()<.5-u);dot(px,py,lie?2.3:1.7+.6*u,lie?'#e9f6f4':mix('#1f6660','#3c948a',near))}}};
  fir(1210,150,1120,0);fir(1612,170,1120,0);fir(1100,230,1130,.35);fir(1722,250,1130,.35);fir(1164,170,1150,.9);fir(1666,190,1150,1);
 }
 if(name=='yoz'){const cx=1640,cy=170;for(let r=0,n=0;r<128;r+=8.2,n++){const c=Math.max(1,Math.round(2*Math.PI*r/8.2));for(let i=0;i<c;i++){const a=i/c*6.283+n*.4;dot(cx+r*Math.cos(a),cy+r*Math.sin(a),3.4-r/128*1.1,grad(['#ffe27a','#f6b72e'],r/128))}}
  for(let k=0;k<36;k++){const a=k/36*6.283;for(let j=0;j<(k&1?5:8);j++)dot(cx+(146+j*11)*Math.cos(a),cy+(146+j*11)*Math.sin(a),2.7-j*.22,`rgba(246,195,67,${.95-j*.1})`)}}
 if(name=='bahor'){
  const branch=(pts,w)=>{for(let t=0;t<=1;t+=.004){const u=1-t,[a,b,c,d]=pts,x=u*u*u*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t*t*t*d[0],y=u*u*u*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t*t*t*d[1];for(let q=0;q<2;q++)dot(x+(R()-.5)*w*(1.2-t),y+(R()-.5)*w*(1.2-t),2,'#b98d72')}};
  branch([[1770,40],[1640,50],[1540,120],[1420,92]],13);branch([[1660,62],[1640,110],[1650,160],[1690,214]],8);branch([[1540,98],[1500,70],[1470,50],[1440,30]],7);branch([[1050,30],[1090,70],[1120,90],[1190,92]],9);
  const P=['#ffe9ee','#f7a8bb'];for(const f of[[1722,48,1.15,10],[1640,84,1.3,40],[1562,112,1.1,0],[1480,104,1.25,25],[1412,88,.9,60],[1690,206,1,15],[1652,150,.85,50],[1446,34,.85,30],[1100,72,1.1,20],[1190,94,.95,45],[1540,46,.7,5]])flower(...f,P);
  for(const[x,y,d,k]of[[1112,196,30,.3],[1204,240,80,.26],[1330,190,140,.3],[1262,130,10,.24],[1560,250,60,.26],[1726,330,120,.3],[1094,390,200,.26],[1736,640,40,.28],[1088,700,100,.3],[1722,820,150,.26]])fill(leafP,[-24,-40,24,40],13,5,'#f9bccb',at(x,y,d,k));
 }
 if(name=='kuz'){const C=[['#ffb347','#e0692a'],['#e8743b','#b83d1c'],['#f3c053','#d98a28'],['#b9b45a','#7f8a3c']];
  for(const[x,y,s,d,k,m]of[[1130,90,1.25,-20,0,1],[1330,70,.8,30,3,0],[1470,110,1.35,24,1,1],[1660,80,1.5,-28,2,1],[1712,262,1,50,0,1],[1100,250,.8,60,1,0],[1240,170,.75,-40,2,0],[1610,214,.7,-60,3,0],[1104,820,.8,20,3,0],[1716,700,.8,-30,2,0],[1690,900,.95,70,1,1],[1112,960,.9,-50,0,1]])fill(m?maple:leafP,[-50,-52,50,50],5.2/s**.5,2.3/s**.5,(a,b)=>grad(C[k],(b+50)/100),at(x,y,d,s));}
 // ладонь; кончик безымянного пальца в данных сайта пустой, дополняем
 for(let n=0,k=0;n<900;n++){const w=R()*6.283,q=26*Math.sqrt(R()),a=.784+q*Math.cos(w)/PALM.w,b=.127+q*Math.sin(w)/PALM.h;if(!pts.some(p=>Math.hypot((p[0]-a)*PALM.w,(p[1]-b)*PALM.h)<8.5))pts.unshift([a,b,false])}
 for(const[x,y,l]of pts)dot(PALM.x+x*PALM.w,PALM.y+y*PALM.h,l?3.3:2+2.1*y,l?S.leaf:grad(S.palm,y));
 // земля закрывает запястье
 if(name=='qish'){ground(x=>1082+20*Math.sin(x/95)+12*Math.sin(x/41+1),['#ffffff','#cfe7e8','#7db9bc'],6.6,3)}
 if(name=='bahor'||name=='yoz'){const spr=name=='bahor';ground(x=>1096+16*Math.sin(x/90)+9*Math.sin(x/37),spr?['#8fcf7c','#3f9560','#1f6a4a']:['#a9d65a','#4fa04c','#1f7040'],6.8,2.9);
  for(let i=0;i<120;i++){const x=PX+R()*PW,b=1112+16*Math.sin(x/90)+9*Math.sin(x/37)+R()*20,h=18+R()*46,k=(R()-.5)*26;for(let t=0;t<1;t+=5/h)dot(x+k*t*t,b-h*t,2.3-t*1.1,spr?'#7cc479':'#93cc5c')}
  const X=spr?[1092,1150,1206,1262,1552,1606,1664,1722]:[1086,1140,1212,1256,1560,1622,1676,1730];X.forEach((x,i)=>{const h=[118,86,130,70][i%4],b=1128,k=(i%3-1)*10;for(let t=0;t<1;t+=.04)dot(x+k*t*t,b-h*t,2.4,'#6fb868');
   if(spr){const p=new Path2D('M-19,-34 L-9,-22 L0,-40 L9,-22 L19,-34 C24,-6 14,10 0,10 C-14,10 -24,-6 -19,-34 Z');fill(p,[-24,-42,24,12],5.2,2.4,(a,c)=>grad(i%2?['#ff9a8b','#d8434e']:['#ffd6df','#ee7f9b'],(c+40)/50),at(x+k,b-h,k*.8,1.05))}
   else{const p=new Path2D('M0,-24 A24,22 0 1,0 .1,-24 Z');fill(p,[-26,-28,26,26],5.4,2.5,(a,c)=>a*a+c*c<34?'#26301d':grad(['#ff9468','#e5482d'],(c+24)/48),at(x+k,b-h,0,1.02))}});}
 if(name=='kuz'){ground(x=>1096+18*Math.sin(x/90+2)+9*Math.sin(x/37),['#f0a04a','#c25a26','#7a3416'],6.8,3);const C=[['#ffc163','#e0692a'],['#ee8246','#b83d1c'],['#f8cf6a','#d98a28'],['#c4bf66','#7f8a3c']];
  for(let i=0;i<17;i++){const x=PX+16+i*41,y=1108+R()*96,s=.72+R()*.5,d=R()*360,m=R()<.6?maple:leafP;g.save();g.transform(...at(x,y,d,s*1.06));g.fillStyle='#4a2612';g.fill(m);g.restore();fill(m,[-50,-52,50,50],5.6/s**.5,2.5/s**.5,(a,b)=>grad(C[i%4],(b+50)/100),at(x,y,d,s))}}
 g.restore();
}
