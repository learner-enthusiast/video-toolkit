// Preview entry for StickFigure, kept out of _preview/ because it needs the stick engine (scaffold --stickman).
// Sample data only. From a project's work/remotion/:
//   gpu-run npx remotion still src/shared/StickFigure/preview.tsx Preview-StickFigure <toolkit>/components/code/StickFigure/preview.png --frame=60
import React from 'react';
import {AbsoluteFill, Composition, registerRoot} from 'remotion';
import {C, gridBg, inter} from '../theme';
import {P} from '../../stickman/stick';
import {StickFigure, StickSleeper} from './StickFigure';

const Preview: React.FC = () => (
  <AbsoluteFill style={gridBg()}>
    <div style={{position: 'absolute', left: 65, top: 48}}>
      <StickSleeper w={920} h={520}>
        <div style={{fontFamily: inter, fontWeight: 800, fontSize: 48, color: C.text, textAlign: 'center', lineHeight: '96px'}}>an idea</div>
      </StickSleeper>
    </div>
    <svg width={1080} height={1080} style={{position: 'absolute'}}>
      <StickFigure x={230} y={852} scale={1.7} pose={{...P.shrug, head: 14}} seed={1} />
      <StickFigure x={540} y={852} scale={1.7} pose={{...P.cheer, la1: -135, la2: -15, ra1: 135, ra2: 15}} seed={2} />
      <StickFigure x={800} y={852} scale={1.7} pose={P.pointR} seed={3} />
    </svg>
  </AbsoluteFill>
);

registerRoot(() => <Composition id="Preview-StickFigure" component={Preview} width={1080} height={1080} fps={30} durationInFrames={90} />);
