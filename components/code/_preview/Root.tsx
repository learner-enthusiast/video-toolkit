// Preview harness for the component library: one Still per component with default props, used to make each <Name>/preview.png.
// Content here (text, numbers) is sample data only. Render: see components/code/README.md.
import React from 'react';
import {Composition, Freeze, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, gridBg, inter} from '../theme';
import {TurnLanes} from '../TurnLanes/TurnLanes';
import {PipelineLanes} from '../PipelineLanes/PipelineLanes';
import {MergeBoxes} from '../MergeBoxes/MergeBoxes';
import {BrowserWait} from '../BrowserWait/BrowserWait';
import {Tag, TagPop} from '../Tag/Tag';
import {Stamp} from '../Stamp/Stamp';
import {RoughPaper, Ink} from '../RoughPaper/RoughPaper';
import {LockKeys, KeyGlyph} from '../LockKeys/LockKeys';
import {LayerStack, NoteCard, layerRects} from '../MemoryLayers/MemoryLayers';
import {Checklist} from '../Checklist/Checklist';
import {MathStrip} from '../MathStrip/MathStrip';
import {SourceChip} from '../SourceChip/SourceChip';
import {SeriesTag} from '../SeriesTag/SeriesTag';
import {ProgressMascot} from '../ProgressMascot/ProgressMascot';
import {HookHeadline, HookPage, HookStack} from '../Headline/Headline';
import {column} from '../layout/column';
import {CodeCard} from '../CodeCard/CodeCard';
import {ThresholdRing} from '../ThresholdRing/ThresholdRing';
import {DualMeter, BudgetBar} from '../DualMeter/DualMeter';
import {TradeScale} from '../TradeScale/TradeScale';
import {PullRequestCard} from '../PullRequestCard/PullRequestCard';
import {RoutingLadder} from '../RoutingLadder/RoutingLadder';
import {GraphBuild} from '../GraphBuild/GraphBuild';
import {TicketCard} from '../TicketCard/TicketCard';
import {CalendarFlip} from '../CalendarFlip/CalendarFlip';
import {SyntaxTree} from '../SyntaxTree/SyntaxTree';
import {CounterPair} from '../CounterPair/CounterPair';
import {OtpSpam} from '../OtpSpam/OtpSpam';
import {PhoneStrip} from '../PhoneStrip/PhoneStrip';
import {CallTimeline} from '../CallTimeline/CallTimeline';
import {IncidentCard} from '../IncidentCard/IncidentCard';
import {TerminalCard} from '../TerminalCard/TerminalCard';
import {DefinitionChip} from '../DefinitionChip/DefinitionChip';
import {ProviderNode} from '../ProviderNode/ProviderNode';
import {RetryStorm} from '../RetryStorm/RetryStorm';
import {CircuitBreakerMCB} from '../CircuitBreakerMCB/CircuitBreakerMCB';
import {FallbackLadder} from '../FallbackLadder/FallbackLadder';
import {ErrorTriage} from '../ErrorTriage/ErrorTriage';
import {JsonValidator} from '../JsonValidator/JsonValidator';
import {CustomerBurn} from '../CustomerBurn/CustomerBurn';
import {AppTile, SrvTile, Wire, Booths} from '../PhoneLine/PhoneLine';
import {TicketSlip} from '../TicketSlip/TicketSlip';
import {XMark, TickMark} from '../glyphs';
import {QueueShield} from '../QueueShield/QueueShield';
import {QuotaTank} from '../QuotaTank/QuotaTank';
import {JsonlFile} from '../JsonlFile/JsonlFile';
import {Machine, GpuRow} from '../LaundryToGpu/LaundryToGpu';
import {OutputShuffle} from '../OutputShuffle/OutputShuffle';
import {DeadlineLane} from '../DeadlineLane/DeadlineLane';

import {PhoneMockup} from '../PhoneMockup/PhoneMockup';
import {TokenStream} from '../TokenStream/TokenStream';
import {TokenBlocks} from '../TokenBlocks/TokenBlocks';
import {PromptStack} from '../PromptStack/PromptStack';
import {PrefixMatch} from '../PrefixMatch/PrefixMatch';
import {KycCounter} from '../KycCounter/KycCounter';
import {BillCard} from '../BillCard/BillCard';
import {TokenDictionary} from '../TokenDictionary/TokenDictionary';
import {ExamSheet, RoughSheet} from '../ExamSheet/ExamSheet';
import {BarCompare} from '../BarCompare/BarCompare';
import {FlowLanes} from '../FlowDiagram/FlowDiagram';
import {LineChart} from '../LineChart/LineChart';
import {ChatBubble} from '../ChatBubble/ChatBubble';
import {CamFrame} from '../brand2/CamFrame/CamFrame';
import {HighlighterText} from '../brand2/HighlighterText/HighlighterText';
import {ReceiptCard} from '../brand2/ReceiptCard/ReceiptCard';
import {AlertFlash} from '../brand2/AlertFlash/AlertFlash';
import {NumberList} from '../brand3/NumberList/NumberList';
import {TimerRing} from '../brand3/TimerRing/TimerRing';
import {HazardTape} from '../HazardTape/HazardTape';
import {HandMark} from '../HandMark/HandMark';
import {TextMorph} from '../TextMorph/TextMorph';
import {CoverWipe} from '../CoverWipe/CoverWipe';
import {Hatch, HatchBar, WaveGrid} from '../Hatch/Hatch';
import {LinkedSlider} from '../LinkedSlider/LinkedSlider';
import {CubeField} from '../CubeField/CubeField';
import {SnapshotStack} from '../SnapshotStack/SnapshotStack';
import {BoxProvider} from '../layout/BoxProvider';
import type {LayoutKey} from '../worlds/_base/framing';
import {HexScramble} from '../HexScramble/HexScramble';

/** the 972x970 grid card every scene is drawn in */
const Stage: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div style={{width: 1080, height: 1080, background: C.bg, position: 'relative'}}>
    <div style={{position: 'absolute', left: 54, top: 55, width: 972, height: 970, boxSizing: 'border-box', ...gridBg(), border: BORDER, borderRadius: R, boxShadow: SHADOW, overflow: 'hidden'}}>{children}</div>
  </div>
);
const At: React.FC<{x: number; y: number; children: React.ReactNode}> = ({x, y, children}) => <div style={{position: 'absolute', left: x, top: y}}>{children}</div>;

import {SearchField} from '../VectorSpaceMiss/VectorSpaceMiss';
import {EmbeddingIntake} from '../EmbeddingMap/EmbeddingMap';
import {RankRows} from '../RankedList/RankedList';
import {FusionMath} from '../FusionMath/FusionMath';
import {SearchPanel, SearchRow} from '../SearchPanel/SearchPanel';
import {WordWeights} from '../WordWeights/WordWeights';
import {ThreadLanes} from '../ThreadLanes/ThreadLanes';
import {SearchBranches} from '../SearchBranches/SearchBranches';

const previews: Record<string, React.FC> = {
  VectorSpaceMiss: () => <Stage><At x={110} y={115}><SearchField w={860} h={850} query="Find the latest API" destinations={['v1','v2']} at={0} land={30} wrongLabel close /></At></Stage>,
  EmbeddingMap: () => <Stage><At x={110} y={190}><EmbeddingIntake w={860} h={650} items={[{text:'Find similar',at:0},{text:'Search by meaning',at:5}]} modelAt={0} /></At></Stage>,
  RankedList: () => <Stage><At x={140} y={235}><RankRows w={800} h={550} title="Search results" items={[{id:'a',label:'Guide A',rank:1,score:'0.82'},{id:'b',label:'Guide B',rank:2,score:'0.78'}]} winner="b" winAt={30}/></At></Stage>,
  FusionMath: () => <Stage><At x={110} y={105}><FusionMath w={860} h={870} title="Rank fusion" formula="Σ 1 / (60 + rank)" cards={[{label:'Guide A',rank:'1 + 3',denominator:'1/61 + 1/63',total:'0.0323'},{label:'Guide B',rank:'2 + 1',denominator:'1/62 + 1/61',total:'0.0325'}]} source="Example · rank fusion" formulaAt={0} denominatorAt={5} sumAt={10} winsAt={30} /></At></Stage>,
  SearchPanel: () => <Stage><At x={110} y={190}><SearchPanel w={860} h={650} title="Search results"><SearchRow at={0}>Guide A</SearchRow><SearchRow at={5}>Guide B</SearchRow><SearchRow at={10} good>Guide C</SearchRow></SearchPanel></At></Stage>,
  WordWeights: () => <Stage><At x={110} y={115}><WordWeights w={860} h={850} title="Exact matches" words={['find','the','latest','API','v2']} focus={4} result="1 · API v2" at={0} rare={10} top={35} /></At></Stage>,
  ThreadLanes: () => <Stage><At x={110} y={180}><ThreadLanes w={860} h={700} title="Exclusive lock" labels={['Thread 1','Thread 2','Thread 3','Thread 4']} activeLabel="LOCK" waitingLabel="WAIT" at={0}/></At></Stage>,
  SearchBranches: () => <Stage><At x={110} y={90}><SearchBranches w={860} h={900} multi title="Query variants" query="Find the latest API" entries={['API version','Release notes','Latest API']} results={['Guide A','Guide B','Guide B']} mergeLabel="Rank fusion" payoff="Guide B" at={0} search={5} merge={25} hit={40} miss={35}/></At></Stage>,

  HexScramble: () => <Stage><At x={80} y={300}><HexScramble text="Hey, lunch today?" at={200} size={52} /></At><At x={80} y={440}><HexScramble text="Hey, lunch today?" at={53} size={52} /></At><At x={80} y={580}><HexScramble text="Hey, lunch today?" at={-100} size={52} /></At></Stage>,
  PhoneStrip: () => <Stage><At x={0} y={300}><PhoneStrip at={-100} calls={[{label: 'call 1', at: -100, hangAt: -60}, {label: 'call 2', at: -100}]} slot={{at: -100, label: 'kill switch', fillAt: -50, fillLabel: 'ac.abort()'}} /></At></Stage>,
  CallTimeline: () => <Stage><At x={36} y={240}><CallTimeline at={-200} seconds={40} leaveAt={2} tokRate={50} stopAt={40} run={{start: -190, leave: -170, end: -60}} money={{perTok: 0.0047, prefix: '₹'}} tag="example" foot="example · prices vary by model" verdict={{at: -50, text: 'read: 100 · paid: 2,000', tone: 'dim'}} /></At></Stage>,
  IncidentCard: () => <Stage><At x={40} y={120}><IncidentCard at={-100} tag="real incident · one report" rows={[{text: '5 requests', at: -90}, {text: 'kept generating', at: -80}]} stat={{value: '12,000+', unit: 'tokens each', at: -70}} source={{text: 'sample source line', at: -60}}><div style={{marginTop: 18}}><DefinitionChip term="token" def="a piece of text you pay for" at={-50} /></div></IncidentCard></At></Stage>,
  TerminalCard: () => <Stage><At x={40} y={120}><TerminalCard at={-100} cmd={{text: 'curl -N localhost:3000/chat …', at: -90}} keys={{text: '^C', at: -40, note: 'after 2 s'}} log={[{text: 'done: 2,000 tokens', at: -30, tone: 'dim', mark: 'warn', label: 'before'}, {text: 'stopped at 104 tokens', at: -20, tone: 'orange', label: 'after'}]} /></At></Stage>,
  DefinitionChip: () => <Stage><At x={120} y={460}><DefinitionChip term="token" def="a piece of text you pay for" at={-50} size={36} /></At></Stage>,
  Tag: () => (
    <Stage>
      <At x={60} y={80}><div style={{display: 'flex', gap: 16, flexWrap: 'wrap', width: 840}}><Tag label="Summarize" tone="orange" /><Tag label="Draft reply" /><Tag label="redis.get()" monoFont tone="ink" /><Tag label="legacy" tone="dim" /></div></At>
      <TagPop x={60} y={260} at={4} label="pops in on its word" tone="outline" />
    </Stage>
  ),
  Stamp: () => <Stage><Stamp x={486} y={485} at={4} text="Rejected" /><Stamp x={486} y={700} at={10} text="Draft" tone="dim" rotate={4} /></Stage>,
  Checklist: () => <Stage><At x={120} y={260}><Checklist size={52} gap={26} items={[{text: 'Validate input', at: 4}, {text: 'Check the cache', at: 12}, {text: 'Write the log', at: 20}]} /></At></Stage>,
  MathStrip: () => <Stage><At x={70} y={420}><MathStrip size={50} terms={[{text: '1,200', at: 4}, {text: '30', at: 12, op: '×'}, {text: '36,000', at: 20, op: '='}]} /></At></Stage>,
  HookHeadline: () => <div style={{width: 1080, height: 1080, ...gridBg(), position: 'relative'}}><HookPage end={1000} /><HookHeadline lines={['100 people on Zoom.', "Why doesn't your wifi die?"]} accent="wifi die" end={1000} /></div>,
  HookStack: () => (
    <div style={{width: 1080, height: 1080, ...gridBg(), position: 'relative'}}>
      <HookPage end={1000} />
      <HookStack lines={['100 people on Zoom.', "Why doesn't your wifi die?"]} accent="wifi die" end={1000}
        visual={(r, {dark}) => column({x: 0, y: 0, w: r.w, h: r.h}, [{}, {}], {padBottom: 0}).map((c, i) => <div key={i} style={{position: 'absolute', left: c.x, top: c.y, width: c.w, height: c.h, boxSizing: 'border-box', background: dark ? C.darkPanel : C.surface, border: dark ? 'none' : BORDER, borderRadius: R}} />)} />
    </div>
  ),
  SeriesTag: () => <Stage><SeriesTag series="AI System Design" episode={7} at={4} out={90} x={250} y={500} size={44} /></Stage>,
  ProgressMascot: () => <Stage><ProgressMascot width={360} bottom={420} /></Stage>,
  SourceChip: () => <Stage><At x={200} y={440}><SourceChip at={4} size={40}>pricing page, 2026</SourceChip></At></Stage>,
  CodeCard: () => <Stage><At x={60} y={150}><CodeCard at={0} width={850} size={34} cps={50} tags={['server', 'pseudo-code']} lines={['const key = hash(req)', 'if (cache.has(key)) {', '  return cache.get(key) // hit', '}', 'return model(req)']} hl={[{line: 2, at: 6}]} /></At></Stage>,
  ThresholdRing: () => <Stage><div style={{position: 'absolute', left: 486, top: 485, width: 26, height: 26, borderRadius: 99, background: C.text, transform: 'translate(-50%,-50%)'}} /><ThresholdRing x={486} y={485} r={150} at={0} steps={[{at: 10, r: 260}]} label="threshold" labelAt={12} /></Stage>,
  DualMeter: () => <Stage><DualMeter req={0.5} tok={0.72} reqText="3" tokText="7,200" /><BudgetBar x={40} y={885} w={880} h={64} segs={[{frac: 0.45, kind: 'spent', label: 'spent'}, {frac: 0.25, kind: 'held', label: 'held', lock: 1}, {frac: 0.3, kind: 'free'}]} /></Stage>,
  TradeScale: () => <Stage><TradeScale x={486} y={330} at={0} angle={-7} label="trade-off" leftAt={6} rightAt={12} left={<Tag label="Fast" tone="orange" size={40} />} right={<Tag label="Cheap" tone="ink" size={40} />} /></Stage>,
  PullRequestCard: () => (
    <Stage>
      <At x={46} y={70}><PullRequestCard title="Fix typo in README" files="README.md" add={1} del={1} /></At>
      <At x={46} y={290}><PullRequestCard tone="risky" title="Refactor charge flow" files="payments/charge.ts" add={84} del={31} diffAt={4} diff={[{op: '-', text: 'charge(order)'}, {op: '+', text: 'charge(order, key)'}]} warn={{at: 16, text: 'no idempotency key'}} /></At>
      <At x={46} y={700}><PullRequestCard tone="dim" title="Bump version" files="package.json" add={2} del={2} tag={<Tag label="₹5" tone="dim" size={28} />} /></At>
    </Stage>
  ),
  RoutingLadder: () => <Stage><RoutingLadder frameAt={0} prices={{small: '₹5', big: '₹100'}} rungs={[{label: 'Rules', sub: 'path → lane', at: 4}, {label: 'Classifier', sub: 'easy / hard', at: 10}, {label: 'Unsure → Big', sub: 'fail safe', at: 16}, {label: 'Measure', sub: 'cost per review', at: 22}]} active={[{at: 24, i: 1}]} drops={[{at: 14, land: 36, label: 'README', lane: 'small', rung: 0}, {at: 28, land: 50, label: 'charge.ts', lane: 'big', rung: 1}]} /></Stage>,
  GraphBuild: () => {
    const nodes = [{id: 'a', label: 'ApiController', x: 190, y: 200}, {id: 'b', label: 'UserService', x: 486, y: 400}, {id: 'c', label: 'Billing', x: 782, y: 400}, {id: 'd', label: 'AuthService', x: 190, y: 600}, {id: 'e', label: 'Mailer', x: 486, y: 760}, {id: 'f', label: 'invoices', x: 782, y: 760}];
    return (
      <Stage>
        <GraphBuild nodes={nodes} nodeW={240} show={{a: 2, b: 5, c: 8, d: 11, e: 14, f: 17}} edges={[{a: 'a', b: 'b', at: 20}, {a: 'b', b: 'c', at: 23}, {a: 'c', b: 'f', at: 26}, {a: 'a', b: 'd', at: 29}, {a: 'b', b: 'e', at: 32, dashed: true}]}
          clusters={[{label: 'Billing', ids: ['c', 'f'], at: 36}]} tags={[{edge: ['a', 'b'], text: 'found in code', at: 40, dx: -50}, {edge: ['b', 'e'], text: 'guessed', at: 44, tone: 'orange'}]} pulse={{id: 'b', at: 48}} />
      </Stage>
    );
  },
  TicketCard: () => <Stage><At x={106} y={200}><TicketCard id="TASK-101" title="Add CSV export" meta="Sprint 3 · assigned to you" at={2} /></At><At x={106} y={560}><TicketCard id="TASK-101" title="Add CSV export" at={6} size={44} done={20} /></At></Stage>,
  CalendarFlip: () => <Stage><CalendarFlip days={[{label: 'Mon', at: 2}, {label: 'Tue', at: 10}, {label: 'Wed', at: 18}]} files={['router.ts', 'db.ts', 'auth.ts', 'billing.ts']} forgetAt={40} forgetText="context: forgotten" /></Stage>,
  SyntaxTree: () => (
    <Stage>
      <div style={{position: 'absolute', left: 106, top: 60, width: 760, height: 800}}>
        <SyntaxTree file="cart.py" code={['class Cart:', '  def total(self):', '    return sum(self.items)']} codeAt={0}
          nodes={[{id: 'm', label: 'module', kind: 'root', x: 380, y: 290, at: 6}, {id: 'c', label: 'Cart', kind: 'class', x: 380, y: 400, parent: 'm', at: 12}, {id: 'f', label: 'total()', kind: 'function', x: 380, y: 510, parent: 'c', at: 18}, {id: 'k', label: 'sum', kind: 'call', x: 380, y: 620, parent: 'f', at: 24}]} />
      </div>
    </Stage>
  ),
  CounterPair: () => <div style={{width: 1080, height: 1080, background: C.punchBg, position: 'relative'}}><div style={{position: 'absolute', left: 54, top: 250, width: 972, height: 600}}><CounterPair left={{label: 'Attempts', to: 1200, at: 2, dur: 30}} right={{label: 'Successes', value: 0, at: 36}} y={0} /></div></div>,
  OtpSpam: () => <Stage><div style={{position: 'absolute', left: 54, top: 52, width: 972, height: 975}}><OtpSpam taps={[4, 20, 36]} chipsAt={[6, 22]} toastAt={40} /></div></Stage>,
  ProviderNode: () => <Stage><At x={60} y={200}><ProviderNode label="Primary API" sub="down" dim={0.6} badge={<XMark size={48} />} /></At><At x={560} y={200}><ProviderNode label="Backup" sub="healthy" ring={1} badge={<TickMark size={52} />} /></At></Stage>,
  RetryStorm: () => <Stage><RetryStorm at={-60} out={1e9} nodeLogo={{file: 'openai.svg', w: 76, h: 76}} nodeLabel="Provider" waveEvery={20} /></Stage>,
  CircuitBreakerMCB: () => <Stage><At x={400} y={260}><CircuitBreakerMCB at={-60} tripAt={20} failAts={[-40, -30, -20]} w={170} /></At></Stage>,
  FallbackLadder: () => <Stage><FallbackLadder x={170} y={20} dropAt={0} landAt={50} rungs={[{label: 'Primary', sub: 'down', at: -60, failAt: 4}, {label: 'Same model, other region', sub: 'second', at: -55, failAt: 22}, {label: 'Other provider', sub: 'third', at: -50, failAt: 38}, {label: 'Human', sub: 'last stop', at: -45}]} /></Stage>,
  ErrorTriage: () => <Stage><ErrorTriage at={-60} items={[{code: '429', lane: 0, at: -50}, {code: '503', lane: 0, at: -40}, {code: '400', lane: 1, at: -30}]} lanes={[{label: 'Retry', tone: 'orange', at: -55}, {label: 'Never retry', tone: 'dim', at: -55}]} /></Stage>,
  JsonValidator: () => <Stage><JsonValidator at={-60} bad={'{ "status": "o'} good={'{ "status": "ok" }'} rejectAt={-40} rerunAt={-20} passAt={-4} /></Stage>,
  CustomerBurn: () => <div style={{width: 1080, height: 1080, background: C.punchBg, position: 'relative'}}><div style={{position: 'absolute', left: 54, top: 55, width: 972, height: 970}}><CustomerBurn tagAt={-90} gridAt={-70} leaveAt={-50} countAt={-40} countTo={1000000} unit="₹1,000" unitNote="per customer" gridLabel="× 2,000 customers" leaveTo="Rival" leaveNote="half leave" counterNote="lost" /></div></div>,
  PhoneLine: () => (
    <Stage>
      <AppTile at={-60} />
      <SrvTile at={-60} glow={1} />
      <Wire calls={[{drawAt: -50, silentAt: -30, snipAt: 40, snipX: 560}]} travels={[{t0: -48, t1: -36, dir: 'up'}]} />
      <Booths booths={[
        {x: 362, logo: 'cloudflare.svg', lw: 102, lh: 34, label: 'Proxy A', at: -60, limit: '100 s', limitAt: -60},
        {x: 486, logo: 'nginx.svg', lw: 104, lh: 22, label: 'Proxy B', at: -60, limit: '60 s', limitAt: -60},
        {x: 610, logo: 'heroku.svg', lw: 104, lh: 29, label: 'Router', at: -60, timer: {t0: 0, t1: 36, to: 30, hotAt: 36}, scissorsAt: 30},
      ]} />
    </Stage>
  ),
  QueueShield: () => <Stage><QueueShield x={300} y={300} w={170} h={300} at={0} floodAt={10} floodFrom={{x: 40, y: 330}} bypassAt={30} bypassFrom={{x: 600, y: 360}} bypassTo={{x: 760, y: 420}} /></Stage>,
  QuotaTank: () => <Stage><QuotaTank x={140} y={190} w={260} h={560} at={0} labelAt={0} drainAt={10} dryAt={40} taps={['Thick tap', 'Thin tap']} /><QuotaTank x={580} y={190} w={320} h={560} at={0} labelAt={0} splitAt={20} flowAgainAt={40} dryAt={0} /></Stage>,
  JsonlFile: () => <Stage><JsonlFile at={0} out={1e9} stackAt={0} counterAt={30} dropAt={1e9} chipAt={40} /></Stage>,
  LaundryToGpu: () => <Stage><div style={{position: 'absolute', left: 60, top: 80}}><Machine size={300} load="one" tone="dim" /></div><div style={{position: 'absolute', left: 560, top: 80}}><Machine size={300} load="full" tone="orange" /></div><GpuRow x={60} y={560} at={0} busy={[0, 1]} spareAt={0} fillAt={60} size={120} /></Stage>,
  OutputShuffle: () => <Stage><OutputShuffle at={0} out={1e9} shuffleAt={4} mapAt={1e9} rewindAt={1e9} fixAt={10} snapAt={20} matchAt={30} /></Stage>,
  TurnLanes: () => <Stage><At x={4} y={260}><TurnLanes scenes={[{at: 0, T: 6, caller: {label: 'Caller', icon: 'user'}, agent: {label: 'Agent', icon: 'bot'}, blocks: [{lane: 'caller', from: 0.2, to: 2.5, grow: [0, 20], label: 'Book a slot'}, {lane: 'agent', from: 3.8, to: 5.9, grow: [20, 40], label: 'reply'}], bracket: {from: 2.5, keys: [{at: 10, to: 3.8}], readouts: [{at: 20, text: '≈ 0.8 s'}]}}]} /></At></Stage>,
  PipelineLanes: () => <Stage><At x={4} y={290}><PipelineLanes vis={[[0, 1]]} axis={[{at: 0, min: -2, max: 5, step: 1, unit: 's'}]} zero={[[0, 1]]} zeroLabel="input ends" bars={['Input', 'Step 1', 'Step 2', 'Step 3'].map((label, k) => ({label, tone: k === 0 ? 'dim' as const : undefined, keys: [{at: 0, from: [-2, -2, 0.2, 0.5][k], to: [0, 0.2, 2, 2.6][k]}]}))} bracket={{vis: [[0, 1]], keys: [{at: 0, from: 0, to: 0.8}], readouts: [{at: 10, text: '≈ 800 ms'}]}} example={[[0, 1]]} /></At></Stage>,
  PipelineLanesDark: () => <div style={{width: 1080, height: 1080, background: C.punchBg, position: 'relative'}}><At x={60} y={290}><PipelineLanes vis={[[0, 1]]} axis={[{at: 0, min: -2, max: 5, step: 1, unit: 's'}]} zero={[[0, 1]]} zeroLabel="input ends" bars={['Input', 'Step 1', 'Step 2', 'Step 3'].map((label, k) => ({label, tone: k === 0 ? 'dim' as const : undefined, keys: [{at: 0, from: [-2, -2, 0.2, 0.5][k], to: [0, 0.2, 2, 2.6][k]}]}))} bracket={{vis: [[0, 1]], keys: [{at: 0, from: 0, to: 0.8}], readouts: [{at: 10, text: '≈ 800 ms'}]}} example={[[0, 1]]} dark /></At></div>,
  MergeBoxes: () => <Stage><At x={4} y={440}><MergeBoxes at={4} split={1000} title="one model" left={{icon: 'mic', label: 'voice in'}} right={{icon: 'volume-2', label: 'voice out'}} /></At></Stage>,
  BrowserWait: () => <Stage><BrowserWait at={0} request={10} full={80} replay={1000} dimAt={1000} out={1000} title="A website" x={54} y={300} /></Stage>,
  DeadlineLane: () => <Stage><DeadlineLane at={0} out={1e9} runFrom={0} runTo={30} deadlineAt={34} peelAt={40} laneAt={50} start="day 1, 6 PM" deadline="day 2, 9 AM" leftover="40 pending" lane="Real-time fallback" /></Stage>,
  TicketSlip: () => <Stage><TicketSlip x={486} y={300} w={380} id="#0001" at={2} sub="we'll call you" /><TicketSlip x={486} y={680} w={340} id="#0002" at={0} sub="job_0002" morphFrom={{text: '{ "jobId": "job_0002" }', at: 30}} /></Stage>,
  PhoneMockup: () => <Stage><At x={60} y={40}><PhoneMockup w={420} h={880} app="TripMate" subtitle="Goa · 5 days" days={[{title: 'Day 1', text: 'Land in Panaji. Check in, then a sunset walk on the beach.'}, {title: 'Day 2', text: 'North Goa: a fort at 9, lunch, the beach by evening.'}, {title: 'Day 3', text: 'Morning: take the ferry to'}]} typeFrom={0} typeTo={40} blinkFrom={42} emptyDays={2} at={0} /></At><At x={520} y={40}><PhoneMockup w={400} h={800} variant="home" app="TripMate" at={0} /></At></Stage>,
  TokenStream: () => <Stage><At x={36} y={100}><TokenStream chips={[' take', ' the', ' ferry', ' to']} cutTail=" Chorão…" from={0} to={24} capAt={46} cap={1000} payAt={4} perTok={0.00085} at={0} /></At></Stage>,
  ExamSheet: () => <Stage><At x={30} y={60}><ExamSheet w={440} h={820} lines={10} fillFrom={0} bellAt={44} penStopAt={48} at={0} /></At><At x={500} y={60}><RoughSheet w={440} h={820} drawFrom={0} drawTo={40} at={0} /></At></Stage>,
  BarCompare: () => <Stage><At x={36} y={380}><BarCompare w={900} max={14000} rows={[{label: 'all calls', value: 14000, tone: 'ink', at: 0}, {label: 'wasted', value: 6000, tone: 'orange', at: 8}]} /></At></Stage>,
  FlowDiagram: () => <Stage><At x={36} y={80}><FlowLanes aAt={0} failAt={10} bAt={14} retryAt={40} at={0} /></At></Stage>,
  LineChart: () => <Stage><At x={36} y={120}><LineChart w={900} h={740} drawAt={0} spikeAt={20} dotAt={44} at={0} /></At></Stage>,
  RoughPaper: () => <Stage><At x={240} y={240}><RoughPaper w={600} h={560} lines={[{text: '4,738 × 29', at: 0, y: 130, size: 56, strikeAt: 30}, {text: '4,738 × 30', at: 2, y: 240, size: 52}, {text: '= 137,402', at: 8, y: 380, size: 60, tone: 'good'}]}><Ink d="M150 460 L450 460" at={20} accent /></RoughPaper></At></Stage>,
  LockKeys: () => <Stage><At x={120} y={280}><LockKeys w={420} h={440} at={0} openAt={30} /></At><At x={640} y={440}><KeyGlyph size={300} color="#888888" /></At></Stage>,
  ChatBubble: () => <Stage><div style={{position: 'absolute', left: 300, right: 40, top: 200}}><ChatBubble role="user" text="Five days in Goa." at={0} size={46} /></div><div style={{position: 'absolute', left: 40, right: 200, top: 420}}><ChatBubble role="bot" text="Here's a day-by-day plan." at={6} size={46} /></div></Stage>,
  // sample data = real Llama 3 output (llama3-tokenizer-js 1.2.0)
  TokenBlocks: () => <Stage><At x={110} y={160}><TokenBlocks w={800} at={0} stagger={3} size={40} label="English" counter="ink" pieces={[{text: 'Your'}, {text: ' order'}, {text: ' reaches'}, {text: ' you'}, {text: ' by'}, {text: ' Friday'}]} highlight={[5]} charCount={{value: 31, at: 20}} /></At><At x={110} y={520}><TokenBlocks w={800} at={10} stagger={3} size={48} font="deva" label="Hindi" counter="orange" pieces={[{text: 'श'}, {text: 'ुक'}, {text: '्रव'}, {text: 'ार'}, {text: '', byte: true}, {text: '', byte: true}, {text: 'र'}, {text: '्ड'}, {text: 'र'}]} charCount={{value: 13, at: 30}} /></At></Stage>,
  TokenDictionary: () => <Stage><At x={54} y={20}><TokenDictionary at={0} entriesAt={4} entries={['Friday', 'order', 'refund', 'delivery', 'reach', 'your', 'will', 'price']} ids={[35720, 1382, 69583, 33490, 23430, 22479, 14724, 6692]} words={[{text: 'order', found: true, pieces: [{text: 'order'}]}, {text: 'ऑर्डर', found: false, font: 'deva', pieces: [{text: '', byte: true}, {text: '', byte: true}, {text: 'र'}, {text: '्ड'}, {text: 'र'}]}, {text: 'refund', found: true, pieces: [{text: 'refund'}]}, {text: 'रिफंड', found: false, font: 'deva', pieces: [{text: 'र'}, {text: 'िफ'}, {text: 'ंड'}]}]} lookAt={[8, 20, 32, 44]} footnote="vocabulary from training text, mostly English · grey = byte" footAt={10} /></At></Stage>,
  PromptStack: () => <Stage><At x={60} y={250}><PromptStack w={800} at={0} clauseAt={0} qAt={4} detailsAt={2} reorderAt={10} lockAt={40} changesAt={40} sysCount="3,000" toolsCount="2,000" tools={['search_policy', 'claim_status', 'find_hospital']} clause="clauses: 4.2 · 7.1 · 9" q="Is my knee surgery covered?" /></At></Stage>,
  PrefixMatch: () => <Stage><At x={160} y={380}><PrefixMatch at={0} step={3} size={28} rows={[['You', 'are', 'the', 'claims', 'assistant', '…'], ['You', 'are', 'the', 'claims', 'bot', '…']]} /></At></Stage>,
  KycCounter: () => <Stage><At x={50} y={160}><KycCounter mode="every" visits={[0, 30]} /></At></Stage>,
  BillCard: () => <Stage><At x={150} y={330}><BillCard w={740} logo="openai.svg" tag="example" strike="₹35.6 lakh" amount="₹3.6 lakh" line="same 5,000 tokens · cached" /></At></Stage>,
  // brand signature pieces: render each preview.png in its own brand
  CamFrame: () => <Stage><CamFrame cam={3} startTime="14-03-2026 02:13:07" kicker="server room" at={0} /></Stage>,
  HighlighterText: () => <Stage><At x={70} y={330}><HighlighterText size={62} lines={['A retry is only safe', 'if the write is', 'idempotent.']} marks={[{word: 'retry', at: 14}, {word: 'idempotent', at: 30}]} /></At></Stage>,
  ReceiptCard: () => <Stage><At x={166} y={220}><ReceiptCard title="usage" rows={[{label: 'input tokens', value: '1,200'}, {label: 'output tokens', value: '2,000'}, {label: 'retries', value: '0'}]} alertRow={{row: 2, value: '14', at: 36}} at={0} /></At></Stage>,
  AlertFlash: () => <Stage><AlertFlash word="Power failure" sub="write not flushed" at={20} size={104} /></Stage>,
  NumberList: () => <Stage><At x={36} y={260}><NumberList items={['Token', 'Context', 'Embedding', 'RAG', 'Agent', 'Eval']} litAt={[10, 20, 30]} /></At></Stage>,
  TimerRing: () => <Stage><At x={276} y={275}><TimerRing from={60} at={0} size={420} /></At></Stage>,
  MemoryLayers: () => <Stage><At x={86} y={40}><div style={{transform: 'scale(0.82)', transformOrigin: '0 0', width: 900}}><LayerStack layers={layerRects(['Logs', 'Notes', 'Wikis', 'Injected']).map((l, i) => (i === 0 ? {...l, art: 'lines' as const} : i === 2 ? {...l, art: 'pages' as const, pages: ['Billing', 'Onboarding'] as [string, string]} : l))} at={[0, 6, 12, 18]} pagesAt={24} /></div></At><At x={86} y={790}><NoteCard label="Plan" value="Free" state="wrong" w={354} /></At><At x={470} y={790}><NoteCard label="Plan" value="Pro" state="fixed" w={354} /></At></Stage>,
  HazardTape: () => <Stage><At x={250} y={170}><div style={{width: 470, height: 300, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: inter, fontWeight: 800, fontSize: 48, color: C.text}}>safe card</div></At><At x={250} y={170}><HazardTape kind="frame" w={470} h={300} at={10} /></At><At x={110} y={680}><HazardTape w={560} at={0} label="LIMIT 24 GB" /></At><At x={110} y={820}><HazardTape w={700} thick={16} at={20} /></At></Stage>,
  HandMark: () => { const Word: React.FC<{x: number; y: number; text: string; kind: 'circle' | 'underline' | 'strike' | 'bracket' | 'box' | 'cross'; at: number; tone?: 'accent' | 'ink' | 'alert'; seed?: number}> = ({x, y, text, kind, at, tone, seed}) => { const w = Math.round(text.length * 31 + 24); return <At x={x} y={y}><div style={{width: w, height: 70, fontFamily: inter, fontWeight: 800, fontSize: 52, color: C.text, display: 'flex', alignItems: 'center', justifyContent: 'center', whiteSpace: 'nowrap'}}>{text}</div><HandMark kind={kind} w={w} h={70} at={at} tone={tone} seed={seed} /></At>; }; return <Stage><Word x={150} y={130} text="-49%" kind="circle" at={0} /><Word x={560} y={130} text="TS-999" kind="underline" at={4} seed={2} /><Word x={120} y={420} text="30 days" kind="strike" at={8} tone="alert" /><Word x={560} y={420} text="rows 3–5" kind="bracket" at={12} tone="ink" /><Word x={110} y={710} text="cache hit" kind="box" at={16} seed={3} /><Word x={580} y={710} text="v1 key" kind="cross" at={20} tone="alert" /></Stage>; },
  TextMorph: () => <Stage><At x={36} y={90}><TextMorph mode="strike" from="Web Developer" to="Software Engineer" at={0} out={88} w={900} size={56} /></At><At x={36} y={430}><TextMorph mode="shuffle" from="LISTEN" to="SILENT" at={6} out={88} w={900} size={96} highlight={['SILENT']} /></At><At x={36} y={680}><TextMorph mode="scramble" from="email: riya@x.com" to="email: [EMAIL_1]" at={10} out={88} w={900} size={52} highlight={['[EMAIL_1]']} /></At></Stage>,
  CoverWipe: () => { const f = useCurrentFrame(); const Cell: React.FC<{x: number; y: number; kind: 'iris' | 'dot' | 'static' | 'pills'; at: number}> = ({x, y, kind, at}) => <div style={{position: 'absolute', left: x, top: y, width: 520, height: 520, overflow: 'hidden', borderRadius: R, border: BORDER}}><div style={{position: 'absolute', inset: 0, ...gridBg(), display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: inter, fontWeight: 800, fontSize: 44, color: f < at ? C.text : C.accent}}>{f < at ? 'face' : 'board'} · {kind}</div><CoverWipe kind={kind} at={at} w={520} h={520} /></div>; return <div style={{width: 1080, height: 1080, background: C.bg, position: 'relative'}}><Cell x={13} y={13} kind="iris" at={64} /><Cell x={547} y={13} kind="dot" at={63} /><Cell x={13} y={547} kind="static" at={60} /><Cell x={547} y={547} kind="pills" at={58} /></div>; },
  Hatch: () => <Stage><At x={80} y={90}><HatchBar w={800} h={90} fill={0.12} fillAt={0} out={88} wasteLabel="wasted: idle GPU" fillLabel="busy" /></At><At x={80} y={250}><HatchBar w={800} h={90} fill={0.05} out={88} reserve reserveAt={10} fillAt={26} wasteAt={42} wasteLabel="wasted 1900 tokens" /></At><At x={80} y={410}><Hatch w={400} h={70} at={20} tone="dim" out={88} /></At><At x={80} y={560}><WaveGrid rows={4} cols={8} at={0} out={88} /></At></Stage>,
  LinkedSlider: () => <Stage><At x={43} y={170}><LinkedSlider ends={['Small batch', 'Big batch']} knob={[{at: 20, value: 0.08}, {at: 62, value: 0.92}]} bars={[{label: 'Throughput', fn: 'up', valueMax: 12000, unit: 'tok/s'}, {label: 'Latency per user', fn: 'up', cost: true, valueMax: 900, unit: 'ms'}]} tags={['low latency', 'high throughput']} recap={{text: 'One dial, one trade-off.', at: 26}} at={0} out={89} w={880} /></At></Stage>,
  CubeField: () => <Freeze frame={118}><Stage><CubeField {...CUBES} /></Stage></Freeze>,
  SnapshotStack: () => <Freeze frame={72}><Stage><SnapshotStack {...SNAPSHOT} /></Stage></Freeze>,
  TurnLanesWave: () => <Stage><At x={4} y={260}><TurnLanes wave scenes={[{at: 0, T: 6, caller: {label: 'Caller', icon: 'user'}, agent: {label: 'Agent', icon: 'bot'}, blocks: [{lane: 'caller', from: 0.2, to: 2.9, grow: [0, 30]}, {lane: 'agent', from: 2.3, to: 5.9, grow: [20, 45]}], bracket: {from: 2.3, keys: [{at: 10, to: 2.9, dur: 20}], readouts: [{at: 30, text: 'overlap', neutral: true}]}}]} /></At></Stage>,
};

const SNAPSHOT = {
  files: [{name: 'app.py', lines: ['def main():', '  serve()']}, {name: 'db.py', lines: ['pool = 8', 'retry = 3']}, {name: 'README', lines: ['# shop', 'run: make']}],
  at: 0, tipAt: 36, stackAt: 54, count: 500, countDur: 96,
  sizeChip: {label: '.git', from: '0.1 MB', to: '1.0 MB', at: 154},
  panel: {rows: [{label: 'code', value: '2.8 MB'}, {label: '.git', value: '1.0 MB', accent: true}], at: 180},
};

const CUBES = {
  at: 0, riseDur: 36,
  commits: [{at: 40, x: 0.14, label: 'commit #1'}, {at: 108, x: 0.52, label: 'commit #2', highlightIndex: 'mark' as const}, {at: 160, x: 0.87, label: 'commit #3'}],
  markAt: 76, markLabel: 'db.py', newBlobAt: 90,
};

/** 9:16 clips for motion checks, one per layout state (not stills: render these as video) */
const boxClip = (node: React.ReactNode, state: 'FULL' | 'SPLIT', layout?: LayoutKey[]): React.FC => () => (
  <BoxProvider state={state} layout={layout}>{node}</BoxProvider>
);
const clips: Record<string, {C: React.FC; frames: number}> = {
  CubeFieldFull: {C: boxClip(<CubeField {...CUBES} />, 'FULL'), frames: 210},
  CubeFieldSplit: {C: boxClip(<CubeField {...CUBES} />, 'SPLIT'), frames: 210},
  CubeFieldSwitch: {C: boxClip(<CubeField {...CUBES} />, 'FULL', [{at: 0, state: 'SPLIT'}, {at: 132, state: 'FULL'}]), frames: 210},
  SnapshotStackFull: {C: boxClip(<SnapshotStack {...SNAPSHOT} />, 'FULL'), frames: 225},
  SnapshotStackSplit: {C: boxClip(<SnapshotStack {...SNAPSHOT} />, 'SPLIT'), frames: 225},
};

export const Root: React.FC = () => (
  <>
    {Object.entries(previews).map(([name, C_]) => <Composition key={name} id={`Preview-${name}`} component={C_} width={1080} height={1080} fps={30} durationInFrames={90} />)}
    {Object.entries(clips).map(([name, {C: C_, frames}]) => <Composition key={name} id={`Clip-${name}`} component={C_} width={1080} height={1920} fps={30} durationInFrames={frames} />)}
  </>
);
