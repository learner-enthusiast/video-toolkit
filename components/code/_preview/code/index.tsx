// Previews of code worlds (they need codehike: a project scaffolded with --code). Render as in components/code/README.md,
// with this file as the entry. Sample data only.
import React from 'react';
import {Composition, Freeze, registerRoot} from 'remotion';
import {C} from '../../theme';
import {DataStructureCanvas} from '../../worlds/DataStructureCanvas/DataStructureCanvas';
import {GIT_TREE, GIT_SHOTS, GIT_LAYOUT} from './gitTree';

const Clip: React.FC = () => <DataStructureCanvas data={GIT_TREE} shots={GIT_SHOTS} layout={GIT_LAYOUT} stepLabel={false} />;

// the SPLIT card on its own, in the 1080 square the other previews use
const Still: React.FC = () => (
  <Freeze frame={290}>
    <div style={{width: 1080, height: 1080, position: 'relative', overflow: 'hidden', background: C.bg}}>
      <div style={{position: 'absolute', top: -41, left: 0, width: 1080, height: 1920}}>
        <DataStructureCanvas data={GIT_TREE} shots={GIT_SHOTS} layout={[{at: 0, state: 'SPLIT'}]} stepLabel={false} />
      </div>
    </div>
  </Freeze>
);

registerRoot(() => (
  <>
    <Composition id="Preview-DataStructureCanvasGitTree" component={Still} width={1080} height={1080} fps={30} durationInFrames={90} />
    <Composition id="Clip-DataStructureCanvasGitTree" component={Clip} width={1080} height={1920} fps={30} durationInFrames={375} />
  </>
));
