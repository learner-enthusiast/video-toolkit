// Spec: components/specs/SearchPanel.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
export const SearchPanel: React.FC<{w:number;h:number;title:string;children:React.ReactNode}> = ({w,h,title,children}) => (
  <div style={{...panel,width:w,height:h,padding:28,display:'flex',flexDirection:'column',gap:20,justifyContent:'space-between',overflow:'hidden',fontFamily:inter,color:C.text}}>
    <div {...fillBox('key','panel-title')} style={{fontSize:46,fontWeight:800}}>{title}</div>
    {children}
  </div>
);

export const SearchRow: React.FC<{children:React.ReactNode;at:number;good?:boolean;bad?:boolean}> = ({children,at,good,bad}) => {
  const f=useCurrentFrame();
  return <div {...fillBox(good||bad?'payoff':'key','search-row')} style={{...panel,background:C.track,padding:20,minHeight:84,fontSize:36,fontWeight:700,opacity:progress(f,at,12),transform:'translateY('+((1-progress(f,at,12))*24)+'px)',border:good?'3px solid '+C.text:bad?'3px solid '+C.accent:BORDER,color:C.text}}>{children}{good?' ✓':bad?' ×':''}</div>;
};

