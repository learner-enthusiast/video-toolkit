# Component index

One-page lookup for every component spec in `components/specs/` and its saved code in `components/code/` (tokens in `code/theme.ts`, Remotion version in `code/REMOTION_VERSION`). **Read this file first; open a spec only when you will use it.** Never bulk-read `components/`. Pick from your scene table, open just those specs. `layout-states.md` is the HEAD / FULL / SPLIT system, not a component.

**Worlds first:** a stage a whole act lives in is in `components/worlds.md`; read it before this list.

**Superseded** (don't start new work with these; specs and code stay): PipelineCanvas, HubSpoke, DiagramBlock, FlowArrow and FlowDiagram's node builder (its FlowLanes stays in use): superseded by SystemCanvas · SequenceFlow: superseded by SequenceWorld.

Names below are plain: each spec is `components/specs/<Name>.md`.

**✓** after a name = approved code saved in `components/code/<Name>/` (import `shared/<Name>/<Name>`, set props). **⇕** = box-aware: it has a tall FULL layout (`specs/BoxLayout.md`); migrate others on their first FULL use (`README.md`). **◇** = draft: code and `preview.png` saved in `components/code/<Name>/` from a motion study (`motion-refs/`), not yet in a finished video; import it like ✓, and the first finished video that uses it promotes it to ✓. No mark = spec-only, needs-cleanup or vendored (the row says which; vendored code is in `code/vendor/`). Cameras, worlds and transitions: `pipeline/motion.md`.

**Row lookup:** the full table (purpose, key props, Code?, variants, last used) is in `components/index-full.md`. Never read it whole; get single rows with `grep -i '^| \[<Name>\]' components/index-full.md` (several at once: `grep -iE '^\| \[(A|B|C)\]' components/index-full.md`).

**Maintenance:** a new spec adds its row to `index-full.md` (sorted by name) and its name to the matching intent group here; saving code adds ✓ here and in the row's `Code?`; all in the same commit.

## Find by intent

- **Compare A vs B:** CompareSplit · BarCompare ✓ · StackCompare · PersistenceCompare · CommitVsChangeset · VolumeDemo · ChoicePills · KeyPicker · LayerStack · HostingOptions · StorageDrawers · VersionTable · VerdictBoard · ToolShelf · TradeScale ✓ · LockDrawer · RankedList
- **Layout (FULL / SPLIT boxes):** BoxLayout ✓ · StageStack ✓ ⇕
- **Process / data flow / architecture:** SystemCanvas ✓ · PipelineLanes ✓ · MergeBoxes ✓ · LoopRing ✓ · SequenceWorld ✓ · FlowDiagram ✓ ⇕ · DiagramBlock · FlowArrow · FlowCard · SequenceFlow · DockerPipeline · PipelineCanvas · ContainerStack · ComposeServices · LayerCache · RuntimeBundle · HubSpoke · BrokerCluster · EventStream · ServerFanout · RerankFunnel · ListMerge · ChunkSlicer · PromptStack ✓ · PrefixMatch ✓ · TocTreeWalk · ProtocolStack · RegistryCalls · DiagnosisArrow · FeedbackLoop · KeyGridScan · VerifyChecklist · SharedIpFunnel · TaskBudget · RoutingLadder ✓ · GraphBuild ✓ · RetryStorm ✓ · CircuitBreakerMCB ✓ · FallbackLadder ✓ · ErrorTriage ✓ · JsonValidator ✓ · ProviderNode ✓ · PhoneLine ✓ · QueueShield ✓ · JsonlFile ✓ · OutputShuffle ✓ · MapWorld ✓ · MapView ✓ · MapPins ✓ · Scene3DWorld · IndexBoard · S2Stage
- **Numbers & stats:** Counter · StatCard · StatBar · Gauge · LoadMeter · DualMeter ✓ · LinkedSlider ◇ · CubeField ✓ ⇕ · SnapshotStack ✓ ⇕ · MathStrip ✓ · LineChart ✓ · PriceTag ✓ · ModelBlock ✓ · GpuRack ✓ · TrainiumNode ✓ · CloudZone ✓ · Recap ✓ · TweetHook ✓ · HoldSettle · RationBags · SlidingCounter · AdoptionHonest · AccountQuotaBar · CheckpointTicket · CostMeter · PrepaidMeter · CohortCounter · IncidentCard ✓ · CounterPair ✓ ⇕ · CustomerBurn ✓ · TokenStream ✓ · TokenBlocks ✓ · BillCard ✓ · NumberList ✓ · ReceiptCard ✓
- **Code & terminal:** CodeMorph ✓ · DataStructureCanvas ✓ · HttpReply · TokenAnatomy · TerminalCrack · TypingIntro · CodeCard ✓ · ComposeServices · FlowCard · PullRequestCard ✓ · TerminalCard ✓ · SyntaxTree ✓ · TokenBlocks ✓
- **Security & auth:** HexScramble ✓ · AlgAttack · CookieToss · DecoderReveal · FooterSeal · ImplicitAssertion · JwksRotation · LocalSeal · PhonePush · PublicVerify · StackBurst · TamperCrack · TokenLifetime · TypedKeyGate · XffSpoof · KeyCard · WristbandGate · HashMachine · PhilosophyDials
- **Rate limits, caching & races:** TokenBucket · LeakyBucket · WindowTimeline · SlidingLog · TwinPhones · TwoServerRace · UpdateRace · RaceTimeline · LeaseToken · RequestFlood · CommandPipe · OtpSpam ✓ ⇕ · CacheTiers · CountdownKey · TaskBudget · QuotaTank ✓ · QueueShield ✓
- **Data & storage:** MemoryLayers ✓ · VramBar ✓ · Hatch ◇ · TableBuild · TableJoin · TableScan · TransactionBox · KafkaLog · SessionMapScale · Server3D · BitRow · DualIndex · ImageManifest · InvertedIndexBuild · RowSplit · VectorSpaceMiss · ContextOverflow · EmbeddingMap · ThresholdRing ✓ · KeyLocker
- **Metaphors & analogies:** RoughPaper ✓ · LockKeys ✓ · StickFigure ✓ · HandDrawn · Buildings · DataPlanPhone · DeliveryTracker · DeskCabinet · FridgeMilk · KitchenChefs · LibraryAnalogy · ShippingContainer · SedanProp · IconMorph · HiddenThinking · PrepaidMeter · PhoneStrip ✓ · CircuitBreakerMCB ✓ · PhoneLine ✓ · TicketSlip ✓ · LaundryToGpu ✓ · TokenDictionary ✓ · KycCounter ✓
- **Text & emphasis:** LottieClip · EvidenceCard ✓ · Headline ✓ · Highlight · Stamp ✓ · Badge · Tag ✓ · TagDrop · StickyNote · SourceChip ✓ · ZoomCard · Checklist ✓ · AnswerGrid · UrlAnatomy · PinnedQuestion · Captions · QuoteCard · CheckCard · TextMorph ◇ · DefinitionChip ✓ · HighlighterText ✓ · MaskRevealUp · LucideIcon ✓ · HazardTape ◇ · HandMark ◇
- **People, avatars & chat:** UserIcon ✓ · TurnLanes ✓ · FaceAvatar · Avatar · ChatBubble ✓ · InterviewBubble · Bubble · LowerThird · PresenterSplit · ReelSplit · FaceTrackedCrop · AvatarRow
- **Timing & progress:** Timeline · Timer · WindowTimeline · RaceTimeline · TableScan · DeliveryTracker · CountdownKey · CallTimeline ✓ · CalendarFlip ✓ · DeadlineLane ✓ · ExamSheet ✓ · TimerRing ✓
- **Branding, logos & credits:** SeriesTag ✓ · IconRail · IconMorph · Thumbnail · PartBadge · UrlPill ✓ · CreditCTA
- **Openers / hooks:** StageStack ✓ ⇕ · TypingIntro · OtpSpam ✓ ⇕ · Headline ✓ · PinnedQuestion
- **Endings & CTAs:** EndCard ✓ · CreditCTA · CanvasZoomOut · AnswerGrid · VerdictBoard · Checklist ✓
- **Frames, screenshots & transitions:** BrowserWait ✓ · ArticleWall ✓ · Card · ScreenshotKenBurns · Highlight · PhoneMockup ✓ · PhoneBezel ✓ · ProductCard · ShatterTransition · Bubble · PolaroidDrop · ReceiptStack · TicketCard ✓ · TicketSlip ✓ · CamFrame ✓ · AlertFlash ✓ · ZoomPanFrame ✓ · WhipPan ✓ · PushThrough ✓ · VenetianBlinds ✓ · Transit ✓ · CallGrid ✓ · CoverWipe ◇
- **Carousel:** Carousel
