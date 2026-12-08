// Preview entry for LoopRing, kept out of _preview/ because it needs the stick engine (scaffold --stickman).
// Sample data only. From a project's work/remotion/:
//   gpu-run npx remotion still src/shared/LoopRing/preview.tsx Preview-LoopRing <toolkit>/components/code/LoopRing/preview.png --frame=60
import React from 'react';
import {AbsoluteFill, Composition, registerRoot} from 'remotion';
import {gridBg} from '../theme';
import {LoopRing} from './LoopRing';

const Preview: React.FC = () => (
  <AbsoluteFill style={gridBg()}>
    <div style={{position: 'absolute', left: -40, top: -10}}>
      <LoopRing
        stations={['Read', 'Plan', 'Edit', 'Run'].map((label, i) => ({label, sub: `step ${i + 1}`, at: 0}))}
        nodes={['TRIGGER', 'CHECK', 'STOP'].map((label, i) => ({id: label, label, deg: 45 + i * 90, appear: 0, lit: i < 2 ? 20 : 999}))}
        dot={[{at: 0, deg: 0}]}
        grow={0}
        outerAt={0}
        centre={{at: 0, text: 'model + tools'}}
        flag={{at: 10, doneAt: 999, text: 'DONE?', doneText: 'DONE ✓'}}
      />
    </div>
  </AbsoluteFill>
);

registerRoot(() => <Composition id="Preview-LoopRing" component={Preview} width={1080} height={1080} fps={30} durationInFrames={90} />);
