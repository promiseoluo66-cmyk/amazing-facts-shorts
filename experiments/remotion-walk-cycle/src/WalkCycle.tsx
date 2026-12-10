import React from 'react';
import {interpolate, staticFile, useCurrentFrame} from 'remotion';

type Point = {x: number; y: number};
type Side = 'left' | 'right';
type SpriteName = 'head' | 'torso' | 'upper_arm_left' |
  'lower_arm_left' | 'lower_arm_right' | 'hand_left' | 'hand_right' |
  'upper_leg_left' | 'upper_leg_right' | 'lower_leg_left' | 'lower_leg_right' |
  'foot_left' | 'foot_right';

const SCALE = 1.18;
const WALK_PERIOD = 24;
const ASSET: Record<SpriteName, string> = {
  head: 'head.png', torso: 'torso.png', upper_arm_left: 'upper_arm_left.png',
  lower_arm_left: 'lower_arm_left.png', lower_arm_right: 'lower_arm_right.png',
  hand_left: 'hand_left.png', hand_right: 'hand_right.png',
  upper_leg_left: 'upper_leg_left.png', upper_leg_right: 'upper_leg_right.png',
  lower_leg_left: 'lower_leg_left.png', lower_leg_right: 'lower_leg_right.png',
  foot_left: 'foot_left.png', foot_right: 'foot_right.png'
};
const SIZE: Record<SpriteName, [number, number]> = {
  head: [293,296], torso: [247,279], upper_arm_left: [84,190],
  lower_arm_left: [75,293], lower_arm_right: [56,294],
  hand_left: [128,149], hand_right: [119,154],
  upper_leg_left: [78,239], upper_leg_right: [79,239],
  lower_leg_left: [56,227], lower_leg_right: [60,226],
  foot_left: [149,108], foot_right: [166,115]
};

const limbEnd = (anchor: Point, sprite: SpriteName, pivotY: number, angle: number): Point => {
  const radians = angle * Math.PI / 180;
  const length = SIZE[sprite][1] * SCALE * (1 - pivotY);
  // SVG's screen-space positive rotation moves a downward vector left; the
  // Pillow rig uses the opposite sign convention for its endpoint helper.
  return {x: anchor.x - Math.sin(radians) * length, y: anchor.y + Math.cos(radians) * length};
};

const Sprite: React.FC<{name: SpriteName; anchor: Point; pivot: [number,number]; angle?: number}> =
({name, anchor, pivot, angle=0}) => {
  const width = SIZE[name][0] * SCALE;
  const height = SIZE[name][1] * SCALE;
  const transform = 'translate(' + anchor.x + ' ' + anchor.y + ') rotate(' + angle + ') translate(' +
    (-width*pivot[0]) + ' ' + (-height*pivot[1]) + ')';
  return <g transform={transform}><image href={staticFile(ASSET[name])} x={0} y={0} width={width} height={height} preserveAspectRatio="none" /></g>;
};

export const FactShockWalkCycle: React.FC = () => {
  const frame = useCurrentFrame();
  const phase = 2 * Math.PI * frame / WALK_PERIOD;
  const swing = Math.sin(phase);
  const bob = Math.abs(Math.sin(phase * 2)) * 10;
  const cx = 540;
  const baseline = 1510 - bob;
  const torsoH = SIZE.torso[1] * SCALE;
  const torsoW = SIZE.torso[0] * SCALE;
  const footH = Math.max(SIZE.foot_left[1], SIZE.foot_right[1]) * SCALE;
  const lowerH = Math.max(SIZE.lower_leg_left[1], SIZE.lower_leg_right[1]) * SCALE;
  const upperH = Math.max(SIZE.upper_leg_left[1], SIZE.upper_leg_right[1]) * SCALE;
  const hipY = baseline - footH*0.82 - lowerH*0.94 - upperH*0.94;
  const torsoTop = hipY - torsoH;
  const headBottom = torsoTop + torsoH*0.05;

  // The source torso contains its right sleeve, but the left sleeve is a
  // separate sprite. Attach that sleeve at the left shoulder before the
  // torso is drawn, then attach the left forearm at its measured cuff end.
  const leftShoulder = {x:cx - torsoW*0.37, y:torsoTop + torsoH*0.24};
  const leftUpperAngle = -16 + swing*12;
  const leftCuff = limbEnd(leftShoulder, 'upper_arm_left', 0.06, leftUpperAngle);
  const cuffs: Record<Side,Point> = {
    left:leftCuff,
    right:{x:cx + (0.9-0.5)*torsoW, y:torsoTop+0.78*torsoH}
  };

  const legs = (['left','right'] as Side[]).map((side) => {
    const sign = side === 'left' ? -1 : 1;
    const upperAngle = (side === 'left' ? 22 : -22) * swing;
    const lowerAngle = -upperAngle*0.45 + (swing < 0 ? 12 : 0);
    const hip = {x:cx+sign*torsoW*0.19, y:hipY};
    const upperName = ('upper_leg_' + side) as SpriteName;
    const lowerName = ('lower_leg_' + side) as SpriteName;
    const knee = limbEnd(hip, upperName, 0.06, upperAngle);
    const ankle = limbEnd(knee, lowerName, 0.06, lowerAngle);
    return {side,upperAngle,lowerAngle,hip,knee,ankle};
  });
  const arms = (['left','right'] as Side[]).map((side) => {
    const angle = (side === 'left' ? -7 : 7) + (side === 'left' ? -swing : swing)*28;
    const lowerName = ('lower_arm_' + side) as SpriteName;
    return {side,cuff:cuffs[side],angle,wrist:limbEnd(cuffs[side],lowerName,0.06,angle)};
  });
  const scroll = interpolate(frame,[0,239],[0,480]);

  return <svg width={1080} height={1920} viewBox="0 0 1080 1920">
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f5f9ff"/><stop offset="100%" stopColor="#e7f1ff"/></linearGradient>
      <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#d9f2dc"/><stop offset="100%" stopColor="#b5dfbd"/></linearGradient>
    </defs>
    <rect width="1080" height="1920" fill="url(#sky)"/>
    {Array.from({length:8},(_,i)=><circle key={i} cx={((i*173-scroll*0.8)%1300+1300)%1300-110} cy={430+(i%3)*95} r={5+(i%3)*2} fill="#dbeafe"/>)}
    <text x="540" y="180" textAnchor="middle" fontSize="42" fontWeight="800" fill="#183153">REMOTION WALK-CYCLE TEST</text>
    <text x="540" y="238" textAnchor="middle" fontSize="25" fill="#52657f">Fact Shock mascot • 14 approved sprite parts</text>
    <path d="M0 1515 H1080" stroke="#83b78d" strokeWidth="5"/>
    <rect x="0" y="1520" width="1080" height="400" fill="url(#ground)"/>
    {Array.from({length:9},(_,i)=><g key={i} transform={'translate('+((((i*180-scroll)%1260+1260)%1260)-90)+' 1575)'}><path d="M0 0 l-24 30 m24 -30 l25 30" stroke="#83b78d" strokeWidth="5" strokeLinecap="round"/></g>)}

    {/* Both legs stay behind the torso, matching the established rig layer order. */}
    {legs.map(p => {
      const upperName = ('upper_leg_' + p.side) as SpriteName;
      const lowerName = ('lower_leg_' + p.side) as SpriteName;
      const footName = ('foot_' + p.side) as SpriteName;
      const footPivot: [number,number] = p.side === 'left' ? [0.78,0.18] : [0.22,0.18];
      return <React.Fragment key={p.side}>
        <Sprite name={upperName} anchor={p.hip} pivot={[0.5,0.06]} angle={p.upperAngle}/>
        <Sprite name={lowerName} anchor={p.knee} pivot={[0.5,0.06]} angle={p.lowerAngle}/>
        <Sprite name={footName} anchor={p.ankle} pivot={footPivot} angle={-p.lowerAngle*0.2}/>
      </React.Fragment>;
    })}

    {/* Separate left sleeve: drawn first so its shoulder seam tucks under the hoodie. */}
    <Sprite name="upper_arm_left" anchor={leftShoulder} pivot={[0.5,0.06]} angle={leftUpperAngle}/>
    <Sprite name="torso" anchor={{x:cx,y:hipY-torsoH*0.5}} pivot={[0.5,0.5]}/>
    <Sprite name="head" anchor={{x:cx,y:headBottom}} pivot={[0.5,0.96]}/>

    {arms.map(p => {
      const handPivot: [number,number] = p.side==='left' ? [0.5,0.9] : [0.36,0.9];
      const lowerName = ('lower_arm_'+p.side) as SpriteName;
      const handName = ('hand_'+p.side) as SpriteName;
      return <React.Fragment key={p.side}>
        <Sprite name={lowerName} anchor={p.cuff} pivot={[0.5,0.06]} angle={p.angle}/>
        <Sprite name={handName} anchor={p.wrist} pivot={handPivot} angle={p.angle*0.15}/>
      </React.Fragment>;
    })}

    <text x="540" y="1745" textAnchor="middle" fontSize="30" fontWeight="700" fill="#254b35">WALK • LOOP • 30 FPS</text>
    <text x="540" y="1795" textAnchor="middle" fontSize="22" fill="#42664b">Checking joint alignment, limb continuity and foot contact</text>
  </svg>;
};
