// version 5 timeline
import * as I from './intro.js';
import * as A from './verse1.js';
import * as P from './pre1.js';
import { PETALS } from '../lib/art.js';
import * as K from './chorus1.js';
import * as R from './rain.js';
import * as D from './day.js';
import * as F from './star.js';
import * as N from './near.js';
import * as W from './pond.js';
import * as LK from './look.js';
import * as FA from './fall.js';
import * as EV from './every.js';
import * as UN from './under.js';
import * as BU from './burst.js';
import * as FI from './fit.js';
import * as O from './end.js';
const s = (id, t0, t1, make, need, maps, files = []) => ({ id, t0, t1, dur: t1 - t0, make, need, maps, files }), SKY = ['assets/hi/SKY.png', 'assets/hi/CL1.png', 'assets/hi/CL2.png', 'assets/hi/CL3.png', 'assets/hi/ROOF.png'], SM = ['CL1', 'CL2', 'CL3', 'ROOF'];
export const SHOTS = [
  s('S01', 0, 12.98, I.veranda, ['N01', 'CH_B1'], ['N01', 'CH_B1', 'CL1', 'CL3', 'V_FRONT', 'HAND_V', 'TRAY2', 'TRAY1', 'TRAY0'], ['V_GARDEN', 'CL1', 'CL3', 'V_FRONT', 'HAND_V', 'TRAY2', 'TRAY1', 'TRAY0', 'N01HL', 'N01HR', 'SH_N10'].map(x => `assets/hi/${x}.png`)),
  s('S04', 12.98, 24.62, A.shadows, ['CH_A6', 'P13', ...PETALS], ['CH_A6', 'CH_A2', 'CH_A5', 'P13', 'N06'], ['SH_N10', 'SH_P14', 'SH_FOX', 'SH_FOX2', 'SH_RAB'].map(x => `assets/hi/${x}.png`)),
  s('S05', 24.62, 35.20, P.reading, ['CH_A6', ...PETALS], ['N06', 'CH_A2', 'CH_A3', 'CH_A4', 'CH_A5', 'CH_A6']),
  s('S08', 35.20, 36.87, K.ember, ['CH_H1'], ['CH_H1']),
  s('S09', 36.87, 42.67, K.over, ['P01', 'P09', 'N02'], ['P01', 'P09', 'N02', ...SM], SKY),
  s('S10', 42.67, 48.80, K.sulk, ['P05', 'P02'], ['P05', 'P02', ...SM], SKY),
  s('S12', 48.80, 54.67, K.strings, ['CH_A6', 'N04'], ['CH_A6', 'N04'], ['assets/bg/PH_01_nomoon.png', 'assets/bg/PH_03_nomoon.png']),
  s('S13', 54.67, 60.90, K.hands, ['P10', 'P11'], ['P10', 'P11'], ['assets/bg/PH_03_nomoon.png']),
  s('S15', 60.90, 72.80, R.cup, ['P15', 'P06'], ['P15', 'P06', 'CUP'], ['assets/hi/CUP.png']),
  s('S16', 72.80, D.T_END, D.day, ['CH_D2', 'P16H'], ['CH_D2', 'P16H'], ['assets/hi/R_DAY.png', 'assets/hi/P_primrose_0.png']),
  s('S18', D.T_END, 94.90, F.fortune, ['P04'], ['P04', 'CL1', 'CL2', 'CL3'], ['CL1', 'CL2', 'CL3'].map(x => `assets/hi/${x}.png`)),
  s('S19', 94.90, N.T_EYE, N.near, ['P07', 'CH_E1'], ['P07', 'CH_E1', 'CL1', 'CL2', 'CL3'], ['CL1', 'CL2', 'CL3'].map(x => `assets/hi/${x}.png`)),
  s('S20', N.T_EYE, 108.92, W.eclipse, ['CH_A1'], ['CH_A1'], ['assets/hi/POND.png']),
  s('S21', 108.92, LK.T_LOOK, LK.look, ['CH_C1', 'P23', 'P23B'], ['CH_C1', 'P23', 'P23B', 'PALM'], ['assets/hi/POND.png', 'assets/hi/PALM.png']),
  s('S22', LK.T_LOOK, FA.T_FALL, FA.fall, ['P24', 'P31'], ['P24', 'P31', 'PALM'], ['POND', 'CORD', 'SPLASH', 'PALM'].map(x => `assets/hi/${x}.png`)),
  s('S23', FA.T_FALL, EV.T_EVERY, EV.every, ['N09', 'P30', 'P29'], ['N09', 'P30', 'P29', 'V_FRONT', 'TRAY0'], ['V_GARDEN', 'POND', 'V_FRONT', 'TRAY0', 'SPLASH', 'CORD'].map(x => `assets/hi/${x}.png`)),
  s('S24', EV.T_EVERY, UN.T_UNDER, UN.under, ['P25', 'P26'], ['P25', 'P26'], ['POND', 'SPLASH', 'CORD'].map(x => `assets/hi/${x}.png`)),
  s('S25', UN.T_UNDER, BU.T_BURST, BU.burst, ['CH_B1', 'P27'], ['CH_B1', 'P27'], ['POND', 'SPLASH', 'CORD'].map(x => `assets/hi/${x}.png`)),
  s('S26', BU.T_BURST, FI.T_FIT, FI.fit, ['P27', 'CH_B1', 'P28', 'A6F'], ['P27', 'CH_B1', 'P28', 'A6F', 'PALM'], ['POND', 'SPLASH', 'CORD', 'PALM', 'SH_MOON'].map(x => `assets/hi/${x}.png`)),
  s('S27', FI.T_FIT, 151.5, O.end, ['CH_F1', 'N07'], ['CH_F1', 'N07', 'CL1', 'CL3', 'V_FRONT', 'TRAY0'], ['V_GARDEN', 'CL1', 'CL3', 'V_FRONT', 'TRAY0'].map(x => `assets/hi/${x}.png`)),
];
