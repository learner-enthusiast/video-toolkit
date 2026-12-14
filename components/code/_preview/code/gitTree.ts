// Sample data for Preview-DataStructureCanvasGitTree and its clip: a commit -> tree -> blob graph in the `graph` kind.
import type {DsData} from '../../worlds/DataStructureCanvas/DataStructureCanvas';
import type {LayoutKey, Shot} from '../../worlds/_base/framing';

const code = [{text: 'def main():'}, {text: '  serve()'}];
const row = (text: string, at: number) => ({text, at});

export const GIT_TREE: DsData = {
  structures: [
    {
      id: 'git', kind: 'graph', x: 0, y: 0,
      items: [
        {id: 'a', value: 'app.py', shape: 'box', x: 250, y: 400, w: 330, h: 180, rows: code, at: 4},
        {id: 'b', value: 'copy.py', shape: 'box', x: 650, y: 400, w: 330, h: 180, rows: code, at: 54, out: 122},
        {id: 'blob1', value: 'a1f3c9e', shape: 'cube', x: 450, y: 660, w: 150, at: 24},
        {id: 'blob2', value: '7d2e41b', shape: 'cube', x: 450, y: 660, w: 150, at: 200},
        {id: 'lib', value: 'tree lib', shape: 'box', x: 740, y: 660, w: 220, h: 100, at: 212},
        {id: 'c2', value: 'e4b7a02', shape: 'circle', x: 450, y: 100, w: 180, at: 236},
        {id: 'c1', value: '9f21c8d', shape: 'circle', x: 150, y: 100, w: 180, at: 266},
      ],
      edges: [['a', 'blob1'], ['b', 'blob1'], ['a', 'blob2'], ['a', 'lib'], ['c2', 'a'], ['c2', 'c1']],
    },
  ],
  steps: [
    {at: 74, ops: [{type: 'mark', ids: ['blob1'], mark: 'active'}]},
    // the card shrinks to its name, which rises
    {at: 104, ops: [{type: 'mark', ids: ['blob1'], mark: 'none'}, {type: 'morph', id: 'a', x: 450, y: 360, w: 220, h: 80, rows: []}]},
    // a tree box draws round the name; blob1 makes room
    {at: 128, ops: [
      {type: 'morph', id: 'blob1', x: 170},
      {type: 'morph', id: 'a', w: 640, h: 270, value: 'tree 4c2e9d1', rows: [
        row('100644 blob a1f3c9e app.py', 146), row('100644 blob a1f3c9e copy.py', 160), row('100644 blob 7d2e41b README', 174), row('040000 tree 9b0c55a lib', 188),
      ]},
    ]},
    {at: 300, ops: [{type: 'move', id: 'git', to: {x: 160, y: 0}}]},
  ],
};

const box = (x: number, y: number, w: number, h: number) => ({x, y, w, h});
export const GIT_SHOTS: Shot[] = [
  {at: 0, focus: box(60, 280, 780, 540), pad: 20},
  {at: 122, focus: box(70, 190, 780, 630), pad: 20, dy: 110},
  {at: 228, focus: box(60, -30, 780, 850), pad: 20, maxZoom: 1.1, dy: 156},
  {at: 298, focus: box(220, -30, 780, 850), pad: 20, maxZoom: 1.1, dy: 156},
  {at: 330, focus: 'overview', maxZoom: 1.1, dy: 154},
];
export const GIT_LAYOUT: LayoutKey[] = [{at: 0, state: 'SPLIT'}, {at: 84, state: 'FULL'}];
