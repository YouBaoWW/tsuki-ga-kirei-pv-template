// shared GLSL: noise, shapes, print textures, the moon. p is always in stage pixels, origin at the frame centre, y up.
export const LIB = `
#define PI 3.14159265
#define TAU 6.2831853
float h11(float n){return fract(sin(n*127.1)*43758.5453);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){float n=h21(p);return vec2(n,h21(p+n+3.7));}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+17.3;a*=.5;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float aa(float d){return clamp(.5-d/max(fwidth(d),1e-4),0.,1.);}          // 1 inside (d<0)
float aaw(float d,float w){return smoothstep(w,-w,d);}
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
float cap(vec2 p,vec2 a,vec2 b,float r){vec2 q=p-a,d=b-a;return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r;}
float box(vec2 p,vec2 b){vec2 d=abs(p)-b;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float ltone(vec2 p,float cell,float v,float ang){p=rot(ang)*p/cell;vec2 f=fract(p)-.5;float r=sqrt(clamp(v,0.,1.))*.72;return aa(length(f)-r);}   // print dots, v = coverage
// seven-treasure and scale-wave traditional repeats, returned as line distance in px
float scales(vec2 p,float r){float d=1e5;for(int j=0;j<3;j++){float row=floor(p.y/(r*.5))+float(j)-1.;vec2 c=vec2((mod(row,2.)*.5+floor(p.x/r-mod(row,2.)*.5+.5))*r*1.,row*r*.5);
  // nearest centre in that row
  vec2 q=p-vec2((floor(p.x/r-mod(row,2.)*.5+.5)+mod(row,2.)*.5)*r,row*r*.5);float l=length(q);if(l<r*.5){d=l;} }return d;}
float hempl(vec2 p,float s){p/=s;p.x*=1.1547;p.y+=mod(floor(p.x),2.)*.5;vec2 a=abs(fract(p)-.5);float hx=abs(max(a.x*1.5+a.y,a.y*2.)-1.);
  vec2 q=fract(p)-.5;float an=atan(q.y,q.x*.866);float sp=abs(sin(an*3.))*length(q);return min(hx*.33,sp*.5)*s;}
// moon surface: three flat tones from warped noise + a few rimmed craters. q = unit disc
float maria(vec2 q){float l=length(q);q*=l<1.?(asin(l)/max(l,1e-3)):1.57;vec2 w=q*1.35+vec2(3.1,1.7);w+=.55*vec2(fbm(w*1.25),fbm(w*1.25+7.3));return fbm(w*1.15+.4);}
vec4 crater(vec2 q){vec2 a=vec2(0);for(int i=0;i<15;i++){float f=float(i);vec2 c=(vec2(h11(f*3.1+1.),h11(f*5.7+2.))*2.-1.)*.86;float r=mix(.022,.092,pow(h11(f*7.3+3.),2.));if(length(c)>.9)continue;
  float l=length(c);vec2 rd=normalize(c),d=q-c;float k=sqrt(max(.08,1.-l*l));d-=rd*dot(d,rd)*(1.-1./k);float e=length(d)-r;float w=fwidth(e)*1.2+.003;
  a.x=max(a.x,smoothstep(w,-w,abs(e+.004)-.0065)*(.55+.45*dot(d/max(length(d),1e-3),vec2(-.6,.8))));a.y=max(a.y,smoothstep(w,-w,e)*.8);}return vec4(a,0.,0.);}
vec3 moonTex(vec2 q,vec3 hi,vec3 mid,vec3 lo){float m=maria(q);float w=.012;vec3 c=mix(hi,mid,smoothstep(.555-w,.555+w,m));c=mix(c,lo,smoothstep(.635-w,.635+w,m)*.75);
  vec4 k=crater(q);c=mix(c,mid,k.y*.35);c=mix(c,hi*1.03,k.x*.8);float l=length(q);c=mix(c,mid,smoothstep(.80,1.,l)*.45);return c;}
float phaseLit(vec2 q,float ph){float x=sqrt(max(0.,1.-q.y*q.y));float t=cos(ph*TAU)*x;return ph<.5? q.x-t : -(q.x+t);}   // >0 lit. ph 0 new .5 full
vec3 screen(vec3 a,vec3 b){return 1.-(1.-a)*(1.-b);}
float star4(vec2 p,float r){p=abs(p);return (pow(p.x/r,.55)+pow(p.y/r,.55)-1.)*r;}
vec3 stars(vec2 p,float T,float dens){vec3 s=vec3(0);for(int k=0;k<2;k++){float g=k==0?96.:210.;vec2 i=floor(p/g),f=(fract(p/g)-.5)*g;vec2 h=h22(i+float(k)*31.);if(h.x<dens){vec2 o=(h22(i+9.1)-.5)*g*.7;float tw=.55+.45*sin(T*(1.5+3.*h.y)+h.x*90.);
  float r=k==0?1.1+1.4*h.y:7.+9.*h.y;float d=k==0?length(f-o)-r:star4(f-o,r);s+=aaw(d,1.1)*tw*(k==0?.8:1.18);}}return s;}
// long mist bands with round ends (a classic picture-scroll device); returns signed distance
float mist(vec2 p,float seed,float s){float d=1e5;for(int i=0;i<5;i++){float f=float(i)+seed*17.;float y=(float(i)-2.)*46.*s+(h11(f+.3)-.5)*20.*s,x=(h11(f+1.3)-.5)*700.*s,l=(150.+520.*pow(h11(f+2.1),1.5))*s,r=(13.+9.*h11(f+3.7))*s;d=smin(d,cap(p,vec2(x-l,y),vec2(x+l,y),r),16.*s);}return d;}
// puffy cel cloud bank: circles sitting on a base line
float puff(vec2 p,float seed,float cell,float amp){float d=p.y+amp*.2;float ix=floor(p.x/cell);for(int i=-2;i<=2;i++){float k=ix+float(i);vec2 h=h22(vec2(k,seed));float r=cell*(.55+.75*h.x);vec2 c=vec2((k+.5+(h.y-.5)*.7)*cell,amp*(.6*h.y*h.x+.12*sin(k*1.7))-r*.35);d=min(d,length(p-c)-r);}return d;}
float grain(vec2 p,float T){return h21(p*.731+fract(T*7.31)*91.7)-.5;}
`;
