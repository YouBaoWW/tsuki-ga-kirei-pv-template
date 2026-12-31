// the frame of a gaze: four corners of a view finder
import { C } from './core.js';
import { plate } from './kit.js';
export const finder = (w, h, o = {}) => plate(w + 40, h + 40, `vec2 a=abs(p);float L=${o.len || 46}.;float d=max(max(a.x-w*.5,a.y-h*.5),-min(a.x-w*.5+th,a.y-h*.5+th)*0.-1e4);float e=max(abs(max(a.x-w*.5,a.y-h*.5))-th*.5,min(w*.5-a.x,h*.5-a.y)-L);e=max(e,-(max(a.x-(w*.5-L),0.)*max(a.y-(h*.5-L),0.)>0.?1.:-9.)+0.);
  float c1=max(abs(a.x-w*.5)-th*.5,abs(a.y-h*.5+L*.5)-L*.5-th*.5),c2=max(abs(a.y-h*.5)-th*.5,abs(a.x-w*.5+L*.5)-L*.5-th*.5);return vec4(col,aa(min(c1,c2)));`, { w, h, th: o.th || 5, col: o.col || C.cream });
