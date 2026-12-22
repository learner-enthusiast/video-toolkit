// Spec: components/specs/EmbeddingMap.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate, spring, useVideoConfig} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
export const EmbeddingIntake: React.FC<{w:number;h:number;items:{text:string;at:number}[];modelAt:number;precise?:boolean;previous?:{text:string;at:number}[]}> = ({w,h,items,modelAt,precise,previous})=>{
  const f=useCurrentFrame();
  const {fps}=useVideoConfig();
  const carrying=precise && f<items[0].at;
  const visible=carrying && previous ? previous : items;
  return <div style={{...panel,width:w,height:h,display:'flex',flexDirection:'column',justifyContent:'center',padding:28,gap:30}}>
    <div {...fillBox('key','embedding-title')} style={{fontSize:42,fontFamily:inter,fontWeight:800,color:C.text,textAlign:'center'}}>{precise ? (carrying?'Beyond normal language':'Exact tokens') : 'Text → meaning'}</div>
    <div style={{display:'grid',gridTemplateColumns:'330px 44px 210px 1fr',alignItems:'center',gap:10}}>
      <div style={{display:'flex',flexDirection:'column',gap:20}}>
        {visible.map((item,i)=>{
          const p=spring({frame:f-item.at,fps,config:{damping:18,stiffness:150}});
          return <div key={item.text} {...fillBox('key','embedding-input-'+i)} style={{visibility:f<item.at?'hidden':'visible',transform:'translateX('+((1-p)*-15)+'px)',background:C.bg,border:BORDER,borderRadius:R,padding:'16px 10px',color:C.text,fontFamily:precise&&!carrying?mono:inter,fontSize:32,fontWeight:700,textAlign:'center',overflowWrap:'anywhere'}}>{item.text}</div>;
        })}
      </div>
      <div style={{fontSize:40,color:C.accent,textAlign:'center'}}>→</div>
      <div {...fillBox('key','embedding-model')} style={{...panel,boxShadow:'none',padding:'28px 8px',textAlign:'center',fontFamily:inter,fontWeight:800,fontSize:32,color:C.text,opacity:Math.max(.65,progress(f,modelAt,10))}}>Embedding<br/>model</div>
      <div style={{display:'flex',flexDirection:'column',alignItems:'center',gap:12}}>
        <svg width="180" height="180" viewBox="0 0 180 180">
          <path d="M 0 90 H 150" stroke={C.accent} strokeWidth={4} fill="none"/>
          {visible.map((item,i)=>{
            const p=progress(f,item.at+5,24);
            return <circle key={item.text} cx={14+120*p} cy={40+i*45+(90-(40+i*45))*p+(i-1)*24*p} r={10} fill={C.accent} opacity={f<item.at?0:1}/>;
          })}
        </svg>
        <div {...fillBox('key','embedding-vector')} style={{fontSize:36,fontWeight:700,fontFamily:inter,color:C.text}}>Vectors</div>
      </div>
    </div>
    {precise && !carrying && f>=items[1].at+12 && <div {...fillBox('key','embedding-loss')} style={{fontSize:38,fontFamily:inter,fontWeight:700,color:C.text,textAlign:'center'}}>Different tokens · similar vectors</div>}
  </div>;
};

