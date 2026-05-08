// TongWorld charter demo — front-end controller.
// Talks to /api/goals and /api/run. Drives 5-stage sequential animation.

const SCORE_FIELDS = [
  ['total', '总分 total'],
  ['goal_alignment', '目标对齐 goal'],
  ['world_grounding', '世界落地 world'],
  ['executability', '可执行性 exec'],
  ['procedural', '程序完备 proc'],
  ['value_alignment', '价值对齐 value'],
  ['compatibility', '内部相容 compat'],
];

// 术语词典：英文 → {zh, desc}。
// 渲染时英文文本会自动包装成 <span class="gloss"> 带 tooltip。
const GLOSSARY = {
  // schema 字段
  'goal_id':            {zh: '目标编号', desc: '原子目标的唯一 ID，TWG-xxx'},
  'name':               {zh: '名称'},
  'category':           {zh: '类别', desc: '目标所属的制度类别，决定使用哪套候选模板'},
  'intent':             {zh: '意图', desc: '一句话说明本目标想解决什么问题'},
  'organization':       {zh: '组织类型'},
  'organization_type':  {zh: '组织类型', desc: '该目标对应的组织（餐厅、农庄、商队等）'},
  'scenes':             {zh: '场景'},
  'scene_tags':         {zh: '场景标签', desc: '本目标可能发生的世界场景'},
  'roles':              {zh: '角色'},
  'objects':            {zh: '物件'},
  'preferred_values':   {zh: '价值偏好', desc: '该目标倾向的 5 维价值向量（秩序/公平/效率/自治/安全）'},
  'required_actions':   {zh: '必为之行', desc: 'world_model 中必须出现的动作'},
  'forbidden_actions':  {zh: '禁为之行'},
  'required_observables': {zh: '必备可观测量'},
  'required_evidence':  {zh: '必备凭证', desc: '判定违章所需的留证渠道'},

  // category / org
  'attendance':       {zh: '出勤'},
  'property':         {zh: '财产保护'},
  'task_execution':   {zh: '任务履行'},
  'restaurant_org':   {zh: '酒店组织'},
  'farm_org':         {zh: '农庄组织'},
  'trade_org':        {zh: '商贸组织'},
  'patrol_org':       {zh: '巡守组织'},

  // roles
  'waiter':           {zh: '侍者'},
  'cook':             {zh: '厨人'},
  'duty_manager':     {zh: '值班主管'},
  'farmer':           {zh: '农人'},
  'organization_member':{zh: '组织成员'},
  'patrol_member':    {zh: '巡守'},
  'courier':          {zh: '递送人'},
  'shop_clerk':       {zh: '掌柜'},

  // objects
  'shift':            {zh: '当值班次'},
  'checkin_record':   {zh: '签到记录'},
  'checkout_record':  {zh: '签退记录'},
  'fenced_land':      {zh: '围栏地'},
  'crop':             {zh: '作物'},
  'owner_tag':        {zh: '物主标识'},
  'delivery_task':    {zh: '递送任务'},
  'contract_record':  {zh: '契约记录'},
  'reward':           {zh: '酬劳'},

  // scenes
  'restaurant':       {zh: '酒肆'},
  'farm':             {zh: '田庄'},
  'territory_border': {zh: '疆界'},
  'shop':             {zh: '商铺'},
  'public_square':    {zh: '广场'},

  // actions
  'CheckIn':          {zh: '签到'},
  'CheckOut':         {zh: '签退'},
  'Harvest':          {zh: '采收'},
  'Deliver':          {zh: '递送'},

  // evidence
  'shift_schedule':   {zh: '排班表'},
  'checkin_log':      {zh: '签到日志'},
  'checkout_log':     {zh: '签退日志'},
  'owner':            {zh: '物主'},
  'position':         {zh: '位置'},
  'owner_log':        {zh: '物主登记'},
  'patrol_report':    {zh: '巡守报告'},
  'task_status':      {zh: '任务状态'},
  'contract_status':  {zh: '契约状态'},
  'task_log':         {zh: '任务日志'},
  'contract_log':     {zh: '契约日志'},

  // 价值维度
  'order':            {zh: '秩序'},
  'fairness':         {zh: '公平'},
  'efficiency':       {zh: '效率'},
  'autonomy':         {zh: '自治'},
  'safety':           {zh: '安全'},

  // AOG / slot 术语
  'AOG':              {zh: 'AND/OR 图', desc: 'And-Or Graph：用 AND 节点表示「全部都要」、OR 节点表示「择其一」的结构化表示，源自 Stochastic AOG / Pursue 框架'},
  'slot':             {zh: '槽位', desc: '章程模板中等待填空的位置'},
  'norm_body':        {zh: '规范主体'},
  'evidence_policy':  {zh: '证据策略'},
  'role_set':         {zh: '角色集合'},
  'scene_set':        {zh: '场景集合'},
  'object_set':       {zh: '物件集合'},
  'event_trigger':    {zh: '事件触发'},
  'time_trigger':     {zh: '时间触发'},
  'state_trigger':    {zh: '状态触发'},
  'obligation':       {zh: '义务'},
  'prohibition':      {zh: '禁令'},
  'mixed_norm':       {zh: '复合规范'},
  'required_action':  {zh: '必为动作'},
  'forbidden_action': {zh: '禁为动作'},
  'evidence_atom':    {zh: '证据原子'},
  'multi_evidence_and':{zh: '多证据-合取', desc: 'A 且 B 同时成立才算证据齐全'},
  'multi_evidence_or':{zh: '多证据-析取', desc: 'A 或 B 任一成立即可'},
  'exception':        {zh: '例外'},
  'enforcement':      {zh: '违章惩处'},
  'appeal':           {zh: '申诉途径'},
  'trigger_parameter':{zh: '触发参数'},
  'enforcement_parameter':{zh: '惩处参数'},
  'appeal_parameter': {zh: '申诉参数'},

  // 算法术语
  'score_hint':       {zh: '分数预估', desc: '候选生成器对该候选给出的先验分，用于 AOG 装配阶段贪心选 best-by-hint'},
  'MCMC':             {zh: '马氏链蒙特卡洛'},
  'family':           {zh: '算子族'},
  'op':               {zh: '算子'},
  'operator':         {zh: '算子'},

  // 这些 token 在不同语境含义不同（既是 slot 名又是算子族名），
  // 用单一释义同时覆盖两种用法
  'trigger':          {zh: '触发条件 / 触发改写族', desc: '作为 slot 表示触发部分；作为 family 表示对触发部分的改写'},
  'scope':            {zh: '适用范围 / 范围改写族'},
  'procedure':        {zh: '程序条款 / 程序改写族'},
  'norm':             {zh: '规范改写族'},
  'evidence':         {zh: '证据 / 证据改写族'},

  // 算子类型
  'replace_slot_candidate':       {zh: '替换槽位候选'},
  'parameter_only_move':          {zh: '只改参数'},
  'evidence_policy_swap':         {zh: '证据策略切换'},
  'coordinated_trigger_evidence_move': {zh: '触发-证据联动'},

  // 节点种类
  'clause_root':      {zh: '条款根节点'},
  'and':              {zh: 'AND 全选'},
  'or':               {zh: 'OR 择一'},
  'terminal':         {zh: '终端节点'},

  // 其他常见
  'seed':             {zh: '初始种子'},
};

// 把字符串包装成「英文 + tooltip 译名」HTML：英文显示原样，hover 出译名+说明
function withGloss(text) {
  if (text == null) return '';
  const s = String(text);
  const entry = GLOSSARY[s];
  if (!entry) return escapeHtml(s);
  const tip = entry.desc ? `${entry.zh}：${entry.desc}` : entry.zh;
  return `<span class="gloss" data-tip="${escapeHtml(tip)}">${escapeHtml(s)}<sup class="gloss-zh">${escapeHtml(entry.zh)}</sup></span>`;
}

// 把 a, b, c 这种逗号列表里的每个 token 单独包 gloss
function withGlossList(items, sep = '、') {
  if (!items || !items.length) return '<span class="muted">—</span>';
  return items.map(withGloss).join(sep);
}

// 各阶段「这是什么」详细说明（HTML）。点头部 ⓘ 折叠/展开。
const STAGE_DOCS = {
  1: `
    <h4>这一步在做什么</h4>
    <p>把<b>原子目标 (AtomicGoal)</b> 和<b>环境约束 (TongWorldModel)</b> 加载进来。原子目标是研究者人工写出的一条<i>制度需求</i>，结构化在 <code>data/seed_goals.json</code> 里；TongWorld 模型则给出本世界存在哪些角色、动作、可观测量、证据渠道、场景。</p>
    <h4>输入 / 输出</h4>
    <ul>
      <li><b>输入</b>：goal_id（如 TWG-001 出勤）</li>
      <li><b>输出</b>：一个 <code>AtomicGoal</code> 对象 + <code>TongWorldModel</code> 对象</li>
    </ul>
    <h4>关键字段</h4>
    <ul>
      <li><code>preferred_values</code>：5 维价值向量 v* = (秩序, 公平, 效率, 自治, 安全)，作为后续 value_alignment 打分的目标。</li>
      <li><code>required_actions / forbidden_actions / required_evidence</code>：硬约束。最终生成的章程必须覆盖这些项，否则 hard_constraints_ok = False。</li>
    </ul>
    <h4>后端调用</h4>
    <pre><code>build_default_world_model()  # data/world_model.json
build_demo_goals()           # data/seed_goals.json</code></pre>
  `,
  2: `
    <h4>这一步在做什么</h4>
    <p>对每个<b>槽位 (slot)</b>，从 world model 里枚举/检索出多个候选填空。比如 <code>required_action</code> 槽可能有「CheckIn」「CheckOut」「同时签到+签退」三个候选；<code>multi_evidence_and</code> 槽可能有「signature ∧ photo」「signature ∧ shift_schedule」等。</p>
    <h4>每个候选自带</h4>
    <ul>
      <li><code>label</code>：人类可读的名字</li>
      <li><code>payloads</code>：实际写到章程节点里的内容</li>
      <li><code>source</code>：来自模板 / world / goal 哪一路</li>
      <li><code>score_hint</code>：先验分 ∈ [0, 1]，用于装配时贪心挑 best</li>
    </ul>
    <h4>为什么需要这一步</h4>
    <p>章程里不是每个槽都「直接抄目标字段」，比如时间触发条件需要从 world 的时间观测量推导；证据策略要根据 evidence 数量决定用 AND 还是 OR。<b>candidate generator</b> 把这些「世界感知 + 模板组合」的工作集中到一处。</p>
    <h4>后端调用</h4>
    <pre><code>generate_candidates(goal, world)  # → CandidateBundle
# 内部对每个 SlotType 跑一组 generator</code></pre>
  `,
  3: `
    <h4>本区在整个项目中的位置</h4>
    <p>这是<b>阶段 2 → 阶段 3</b> 的<b>粘合区</b>。阶段 2（环境约束模型，4/24-5/7）的产出是「环境元素清单 + 章程要素映射表」；阶段 3（AOG 原型，5/8-5/21）才是真正完善 AOG 表示能力的工作。本区把阶段 2 的产出装配成一个<b>初始 AOG 实例</b>，证明「环境要素 → 章程结构」这条接口是通的。</p>
    <h4>这一步具体在做什么</h4>
    <p>把上一步的候选填到固定的 <b>AOG (And-Or Graph)</b> 骨架上，组装出第一版完整章程图，并给一个 6 维分数。</p>
    <h4>什么是 AOG</h4>
    <p>章程不是平铺的字段表，而是层级结构：</p>
    <ul>
      <li><b>AND 节点</b>（蓝色）：子节点全部都要满足。例：「适用范围」= 角色集 ∧ 场景集 ∧ 物件集。</li>
      <li><b>OR 节点</b>（橙色）：子节点择其一。例：「触发」可以是事件触发 / 时间触发 / 状态触发 三选一。</li>
      <li><b>Terminal</b>（绿色）：叶子，承载具体内容（角色名、动作名、证据日志名、参数数值等）。</li>
      <li>读一棵 AOG 时：AND 全展开、OR 取当前选中的一支、Terminal 取文字，拼出来就是一段中文章程。</li>
    </ul>
    <h4>装配策略（本区采用）</h4>
    <p>对每个 OR 槽，<b>贪心</b>挑 score_hint 最高的候选（best-by-hint）。这是一个简单的初始解；阶段 3 之后会引入更复杂的算子搜索（如 MCMC、约束求解）来优化这个初始解。</p>
    <h4>初始 AOG 打分（6 维 + 总分，阶段 2 的可执行性 / 可举证性约束直接落到这里）</h4>
    <pre><code>score(graph) = 0.20·goal_alignment   # 必为/禁为动作覆盖了吗
             + 0.15·world_grounding   # 所有 token 都在 world 里吗
             + 0.20·executability     # 每个 action 有可观测渠道吗
             + 0.10·procedural        # 例外/惩处/申诉齐全吗
             + 0.15·value_alignment   # 隐含价值向量 vs goal 偏好
             + 0.20·compatibility     # 内部一致性
       (- 0.20 if not hard_constraints_ok)</code></pre>
    <h4>后端调用</h4>
    <pre><code>AOGAssembler().assemble(goal, bundle, preferred=best_hints)
score_aog(goal, graph, world)  # → AOGScoreBreakdown</code></pre>
  `,
};

const state = {
  goals: [],
  data: null,
  unlocked: 0,
  // stage 3
  aogLayout: 'tree',  // 'tree' | 'force'
};

// ---- bootstrap ---------------------------------------------------------------
async function bootstrap() {
  bindControls();
  try {
    const r = await fetch('/api/goals');
    const j = await r.json();
    state.goals = j.goals;
    populateGoalSelect();
  } catch (e) {
    alert('加载 goals 失败: ' + e.message);
  }
}

function populateGoalSelect() {
  const sel = document.getElementById('goal-select');
  sel.innerHTML = '';
  state.goals.forEach(g => {
    const opt = document.createElement('option');
    opt.value = g.goal_id;
    opt.textContent = `${g.goal_id} · ${g.name} (${g.category})`;
    sel.appendChild(opt);
  });
}

function bindControls() {
  document.getElementById('run-btn').addEventListener('click', runPipeline);
  const restart = document.getElementById('restart-btn');
  if (restart) restart.addEventListener('click', () => resetStages());
  document.querySelectorAll('.next-btn[data-next]').forEach(btn => {
    btn.addEventListener('click', () => unlockStage(parseInt(btn.dataset.next)));
  });
  document.querySelectorAll('.stage-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const idx = parseInt(chip.dataset.stage);
      if (idx <= state.unlocked) focusStage(idx);
    });
  });

  // AOG 布局切换
  document.querySelectorAll('.layout-btn[data-layout]').forEach(btn => {
    btn.addEventListener('click', () => {
      const layout = btn.dataset.layout;
      if (state.aogLayout === layout) return;
      state.aogLayout = layout;
      document.querySelectorAll('.layout-btn').forEach(b => b.classList.toggle('active', b === btn));
      if (state.data) drawAOG(state.data.initial_aog, '#aog-svg');
    });
  });

  // ⓘ 这是什么 折叠面板：第一次点击时注入 STAGE_DOCS[idx]，再次点击切换显示
  document.querySelectorAll('.info-btn[data-info]').forEach(btn => {
    btn.addEventListener('click', (ev) => {
      ev.stopPropagation();
      const idx = parseInt(btn.dataset.info);
      const panel = document.querySelector(`.info-panel[data-info-panel="${idx}"]`);
      if (!panel) return;
      if (!panel.dataset.injected) {
        panel.innerHTML = STAGE_DOCS[idx] || '';
        panel.dataset.injected = '1';
      }
      const open = !panel.hasAttribute('hidden');
      if (open) {
        panel.setAttribute('hidden', '');
        btn.classList.remove('active');
      } else {
        panel.removeAttribute('hidden');
        btn.classList.add('active');
      }
    });
  });
}

// ---- pipeline run ------------------------------------------------------------
async function runPipeline() {
  const goal = document.getElementById('goal-select').value;
  const btn = document.getElementById('run-btn');
  btn.disabled = true;
  document.getElementById('loading').classList.remove('hidden');
  resetStages(/*soft=*/true);
  try {
    // 后端仍接受 steps 参数（保持兼容），前端不再展示 MCMC 阶段，传 0 即可。
    const r = await fetch(`/api/run?goal=${encodeURIComponent(goal)}&steps=1`);
    if (!r.ok) {
      const err = await r.json().catch(() => ({error: r.statusText}));
      throw new Error(err.error || `HTTP ${r.status}`);
    }
    state.data = await r.json();
    renderStage1();
    unlockStage(1);
  } catch (e) {
    alert('运行失败: ' + e.message);
  } finally {
    btn.disabled = false;
    document.getElementById('loading').classList.add('hidden');
  }
}

function resetStages(soft = false) {
  state.unlocked = 0;
  document.querySelectorAll('.stage').forEach(s => {
    s.classList.remove('unlocked', 'active');
  });
  document.querySelectorAll('.stage-chip').forEach(c => {
    c.classList.remove('unlocked', 'active', 'done');
  });
  if (!soft) {
    state.data = null;
  }
}

function unlockStage(idx) {
  state.unlocked = Math.max(state.unlocked, idx);
  for (let i = 1; i <= idx; i++) {
    const stage = document.querySelector(`.stage[data-stage="${i}"]`);
    const chip = document.querySelector(`.stage-chip[data-stage="${i}"]`);
    stage.classList.add('unlocked');
    chip.classList.add('unlocked');
    if (i < idx) chip.classList.add('done');
  }
  // trigger render for the newly unlocked stage
  if (idx === 2) renderStage2();
  if (idx === 3) renderStage3();
  focusStage(idx);
}

function focusStage(idx) {
  document.querySelectorAll('.stage').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.stage-chip').forEach(c => c.classList.remove('active'));
  const stage = document.querySelector(`.stage[data-stage="${idx}"]`);
  const chip = document.querySelector(`.stage-chip[data-stage="${idx}"]`);
  if (stage) stage.classList.add('active');
  if (chip) chip.classList.add('active');
  if (stage) stage.scrollIntoView({behavior: 'smooth', block: 'start'});
}

// ---- stage 1: goal + constraints --------------------------------------------
function renderStage1() {
  const d = state.data;
  const g = d.goal;
  const tbl = document.getElementById('goal-table');
  tbl.innerHTML = '';
  // [field-key, value-html] —— 列表字段用 withGlossList，单值用 withGloss，长文本不 gloss
  const rows = [
    ['goal_id',           escapeHtml(g.goal_id)],
    ['name',              escapeHtml(g.name)],
    ['category',          withGloss(g.category)],
    ['organization_type', withGloss(g.organization_type)],
    ['scene_tags',        withGlossList(g.scene_tags)],
    ['roles',             withGlossList(g.roles)],
    ['objects',           withGlossList(g.objects)],
    ['intent',            `<span class="muted">${escapeHtml(g.intent)}</span>`],
    ['required_actions',  withGlossList(g.required_actions)],
    ['forbidden_actions', withGlossList(g.forbidden_actions)],
    ['required_evidence', withGlossList(g.required_evidence)],
  ];
  rows.forEach(([k, vHtml]) => {
    const tr = document.createElement('tr');
    // key 列不强制 gloss（避免每行都堆上标），value 列已经在 rows 里手动 gloss 过
    const entry = GLOSSARY[k];
    const keyHtml = entry
      ? `<span class="gloss" data-tip="${escapeHtml(entry.desc ? entry.zh + '：' + entry.desc : entry.zh)}">${escapeHtml(k)}</span>`
      : escapeHtml(k);
    tr.innerHTML = `<td>${keyHtml}</td><td>${vHtml}</td>`;
    tbl.appendChild(tr);
  });

  const valWrap = document.getElementById('value-bars');
  valWrap.innerHTML = '';
  Object.entries(g.preferred_values).forEach(([dim, val], i) => {
    const div = document.createElement('div');
    div.className = 'value-bar';
    div.innerHTML = `<span>${withGloss(dim)}</span><span class="bar"><i style="width:0"></i></span><span>${val.toFixed(2)}</span>`;
    valWrap.appendChild(div);
    setTimeout(() => { div.querySelector('i').style.width = (val * 100).toFixed(0) + '%'; }, 80 + i * 60);
  });

  const ul = document.getElementById('constraints-list');
  ul.innerHTML = '';
  Object.entries(d.constraints).forEach(([k, v]) => {
    const li = document.createElement('li');
    li.innerHTML = `<b>${escapeHtml(k)}</b>${escapeHtml(v)}`;
    ul.appendChild(li);
  });
}

// ---- stage 2: candidates -----------------------------------------------------
function renderStage2() {
  const grid = document.getElementById('candidates-grid');
  grid.innerHTML = '';
  state.data.candidates.forEach((slot, idx) => {
    const card = document.createElement('div');
    card.className = 'slot-card';
    card.style.animationDelay = (idx * 0.04) + 's';
    const best = slot.items.reduce((a, b) => a.score_hint > b.score_hint ? a : b);
    let inner = `<div class="slot-head"><b>${withGloss(slot.slot)}</b><span>${slot.count} 候选</span></div>`;
    slot.items.forEach(item => {
      const cls = item === best ? 'item best' : 'item';
      inner += `<div class="${cls}"><span class="label">${escapeHtml(item.label)}</span><span class="hint" title="score_hint: 候选先验分">${item.score_hint.toFixed(2)}</span></div>`;
    });
    card.innerHTML = inner;
    grid.appendChild(card);
  });
}

// ---- stage 3: AOG + initial breakdown ---------------------------------------
function renderStage3() {
  const d = state.data;
  const aog = d.initial_aog;
  document.getElementById('aog-stats').textContent =
    `(${aog.nodes.length} 节点, ${aog.edges.length} 边)`;

  // —— 自然语言总括 + 子树叙述 ——
  const nar = d.initial_aog_narrative;
  const sumBody = document.getElementById('aog-summary-body');
  if (nar && nar.summary) {
    sumBody.innerHTML = nar.summary
      .split('\n').map(line => `<p>${escapeHtml(line)}</p>`).join('');
    sumBody.classList.remove('muted');
  }
  const subList = document.getElementById('aog-subtrees-body');
  if (subList && nar && nar.subtrees) {
    subList.innerHTML = nar.subtrees.map(s => `
      <div class="subtree-card" data-slot="${escapeHtml(s.slot)}">
        <div class="subtree-title">
          <b>${escapeHtml(s.title)}</b>
          <span class="muted small">/ ${escapeHtml(s.slot)}</span>
        </div>
        <div class="subtree-desc muted small">这一块的作用：${escapeHtml(s.desc)}</div>
        <div class="subtree-narrative">${escapeHtml(s.narrative)}</div>
      </div>
    `).join('');
  }

  drawAOG(aog, '#aog-svg');
  drawBreakdown(d.initial_breakdown, '#initial-breakdown');
  const v = document.getElementById('initial-violations');
  v.innerHTML = '';
  if (d.initial_breakdown.violations.length) {
    d.initial_breakdown.violations.forEach(s => {
      const div = document.createElement('div');
      div.textContent = '· ' + s;
      v.appendChild(div);
    });
  }
}

// 节点种类的「这是什么」一句话；用于 hover/选中时展示
const KIND_DESC = {
  'clause_root': '条款根节点：整个章程的入口，下面挂着 ClauseAND（合取所有大块）+ 各种参数 OR 分支',
  'and':         'AND（全选）：子节点必须全部满足，组合关系是「∧」',
  'or':          'OR（分支选择）：具体是择一、集合式选择还是可选，取决于 selection_mode',
  'terminal':    'Terminal（终端叶子）：实际写入章程的最小语义单位（payload）',
};
const SELECTION_DESC = {
  'exclusive': 'exclusive：子节点择一',
  'set': 'set：可选择一组子节点，不是严格二选一',
  'optional': 'optional：子节点可选',
};
const SLOT_DESC = {
  'scope': '适用范围：这条规约管谁、在哪儿、对什么物件',
  'trigger': '触发条件：什么时候这条条款被「激活」',
  'norm_body': '规范主体：被激活后要求做什么/禁止做什么',
  'evidence_policy': '证据策略：违反或遵守需要什么留证',
  'procedure': '程序条款：例外、惩处、申诉的合集',
  'role_set': '角色集合：哪些 role 受本条款约束',
  'scene_set': '场景集合：在哪些场景下生效',
  'object_set': '物件集合：涉及哪些 object',
  'event_trigger': '事件触发：某个 action 发生时激活',
  'time_trigger': '时间触发：到了某时刻/时段激活',
  'state_trigger': '状态触发：某个状态被观测到时激活',
  'obligation': '义务：要求执行某个动作',
  'prohibition': '禁令：禁止执行某个动作',
  'mixed_norm': '复合规范：同时含义务和禁令',
  'required_action': '必为动作：必须执行的具体 action',
  'forbidden_action': '禁为动作：禁止执行的具体 action',
  'evidence_atom': '证据原子：单条留证渠道',
  'multi_evidence_and': '多证据合取：A 且 B 同时成立才算证据齐备',
  'multi_evidence_or': '多证据析取：A 或 B 任一成立即可',
  'exception': '例外条款：满足这些条件可豁免',
  'enforcement': '惩处条款：违反时怎么处理',
  'appeal': '申诉条款：被处罚后能怎么申诉',
  'trigger_parameter': '触发参数：触发条件里的可调阈值（如 trigger_window 5/10/15 分钟）',
  'enforcement_parameter': '惩处参数：处罚阈值（如 repeat_violation_threshold）',
  'appeal_parameter': '申诉参数（如 appeal_window_hours）',
  'parameter': '参数：实际数值绑定',
  'text_atom': '文本原子：自由文本承载',
};

function drawAOG(aog, selector) {
  const svg = d3.select(selector);
  svg.selectAll('*').remove();
  const bbox = svg.node().getBoundingClientRect();
  const w = bbox.width || 600;
  const h = 520;
  svg.attr('viewBox', `0 0 ${w} ${h}`);

  // 平铺数据 → 给 d3 用的对象
  const nodesById = new Map();
  aog.nodes.forEach(n => nodesById.set(n.id, n));
  const childrenOf = new Map();
  aog.edges.forEach(e => {
    if (!childrenOf.has(e.source)) childrenOf.set(e.source, []);
    childrenOf.get(e.source).push(e.target);
  });

  // 共享：节点尺寸 + 标签 + 选中
  const nodeSize = (kind) => kind === 'clause_root' ? 10 : kind === 'terminal' ? 5 : 7;
  const labelText = (d) => {
    const t = d.label || '';
    return t.length > 18 ? t.slice(0, 16) + '…' : t;
  };

  let nodeSel, linkSel, labelSel;

  function selectNode(d) {
    if (!d) return;
    nodeSel.classed('selected', n => n.id === d.id);
    showNodeDetail(d);
  }

  function attachInteractions(sel) {
    sel.style('cursor', 'pointer')
       .on('click', (ev, d) => selectNode(d));
    sel.append('title').text(d => {
      const slotZh = (GLOSSARY[d.slot_type] || {}).zh || '';
      const kindZh = (GLOSSARY[d.kind] || {}).zh || '';
      const kindDesc = KIND_DESC[d.kind] || '';
      const selectionDesc = d.selection_mode ? `\nselection_mode: ${SELECTION_DESC[d.selection_mode] || d.selection_mode}` : '';
      const slotDesc = SLOT_DESC[d.slot_type] || '';
      return `${d.label}\n[${d.slot_type}${slotZh ? ' / ' + slotZh : ''}] ${d.kind}${kindZh ? ' / ' + kindZh : ''}${selectionDesc}\n\n${kindDesc}\n${slotDesc}`;
    });
  }

  if (state.aogLayout === 'tree') {
    // 层级树布局：以 clause_root 为根、按 edges 构建 hierarchy
    const rootId = aog.root_id;
    function buildHierarchy(id, seen = new Set()) {
      if (seen.has(id)) return null;
      seen.add(id);
      const raw = nodesById.get(id);
      if (!raw) return null;
      const kids = (childrenOf.get(id) || [])
        .map(cid => buildHierarchy(cid, seen))
        .filter(Boolean);
      return Object.assign({}, raw, kids.length ? {children: kids} : {});
    }
    const rootData = buildHierarchy(rootId);
    if (!rootData) return;
    const root = d3.hierarchy(rootData);
    // 按节点数自适应宽度（terminal 多时给更宽空间）
    const treeW = Math.max(w, root.descendants().length * 18);
    d3.tree().size([treeW - 40, h - 60])(root);

    // zoom + pan 容器
    const zoomG = svg.append('g').attr('class', 'zoom-g');
    svg.call(d3.zoom().scaleExtent([0.4, 3]).on('zoom', (ev) => {
      zoomG.attr('transform', ev.transform);
    }));
    const g = zoomG.append('g').attr('transform', `translate(20, 30)`);

    linkSel = g.append('g').selectAll('path').data(root.links()).enter()
      .append('path')
      .attr('class', 'aog-link')
      .attr('d', d3.linkVertical().x(d => d.x).y(d => d.y));

    nodeSel = g.append('g').selectAll('circle').data(root.descendants()).enter()
      .append('circle')
      .attr('class', d => `aog-node kind-${d.data.kind}`)
      .attr('r', d => nodeSize(d.data.kind))
      .attr('cx', d => d.x).attr('cy', d => d.y);
    // 给 hierarchy node 暴露原始字段，方便 selectNode 用
    nodeSel.each(function(d) { Object.assign(d, d.data); });
    attachInteractions(nodeSel);

    labelSel = g.append('g').selectAll('text')
      .data(root.descendants().filter(n => n.data.kind !== 'terminal' || n.depth <= 2))
      .enter().append('text').attr('class', 'aog-label')
      .attr('text-anchor', 'middle').attr('dy', -10)
      .attr('x', d => d.x).attr('y', d => d.y).text(d => labelText(d.data));
  } else {
    // 力导向布局
    const nodes = aog.nodes.map(n => ({...n}));
    const links = aog.edges.map(e => ({source: e.source, target: e.target}));
    const sim = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links).id(d => d.id).distance(36).strength(0.7))
      .force('charge', d3.forceManyBody().strength(-90))
      .force('center', d3.forceCenter(w / 2, h / 2))
      .force('collision', d3.forceCollide().radius(12));

    linkSel = svg.append('g').selectAll('line').data(links).enter()
      .append('line').attr('class', 'aog-link');

    nodeSel = svg.append('g').selectAll('circle').data(nodes).enter()
      .append('circle')
      .attr('class', d => `aog-node kind-${d.kind}`)
      .attr('r', d => nodeSize(d.kind))
      .call(d3.drag()
        .on('start', (event, d) => { if (!event.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
        .on('drag', (event, d) => { d.fx = event.x; d.fy = event.y; })
        .on('end', (event, d) => { if (!event.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));
    attachInteractions(nodeSel);

    labelSel = svg.append('g').selectAll('text').data(nodes.filter(n => n.kind !== 'terminal')).enter()
      .append('text').attr('class', 'aog-label')
      .attr('text-anchor', 'middle').attr('dy', -10)
      .text(d => labelText(d));

    sim.on('tick', () => {
      linkSel.attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
      nodeSel.attr('cx', d => d.x).attr('cy', d => d.y);
      labelSel.attr('x', d => d.x).attr('y', d => d.y);
    });
  }

  // 默认选中根节点
  const root = aog.nodes.find(n => n.id === aog.root_id);
  if (root) selectNode(root);
}

function showNodeDetail(node) {
  const wrap = document.getElementById('aog-node-detail');
  if (!wrap) return;
  const aog = state.data && state.data.initial_aog;
  if (!aog) return;
  // 找父节点和子节点（只用 initial_aog 的拓扑）
  const parents = aog.edges.filter(e => e.target === node.id).map(e => e.source);
  const children = aog.edges.filter(e => e.source === node.id).map(e => e.target);
  const findById = (id) => aog.nodes.find(n => n.id === id);

  const slotZh = (GLOSSARY[node.slot_type] || {}).zh || '';
  const kindZh = (GLOSSARY[node.kind] || {}).zh || '';
  const kindDesc = KIND_DESC[node.kind] || '';
  const slotDesc = SLOT_DESC[node.slot_type] || '';

  let html = `<div class="nd-row"><span class="nd-key">label</span><span class="nd-val"><b>${escapeHtml(node.label)}</b></span></div>`;
  html += `<div class="nd-row"><span class="nd-key">kind</span><span class="nd-val">${withGloss(node.kind)} <span class="muted">${escapeHtml(kindDesc)}</span></span></div>`;
  html += `<div class="nd-row"><span class="nd-key">slot_type</span><span class="nd-val">${withGloss(node.slot_type)} <span class="muted">${escapeHtml(slotDesc)}</span></span></div>`;
  if (node.selection_mode) {
    html += `<div class="nd-row"><span class="nd-key">selection</span><span class="nd-val">${escapeHtml(SELECTION_DESC[node.selection_mode] || node.selection_mode)}</span></div>`;
  }
  html += `<div class="nd-row"><span class="nd-key">id</span><span class="nd-val mono">${escapeHtml(node.id)}</span></div>`;
  html += `<div class="nd-row"><span class="nd-key">父节点</span><span class="nd-val">${
    parents.length ? parents.map(id => {
      const p = findById(id); return p ? `<code>${escapeHtml(p.label)}</code> <span class="muted">[${p.kind}]</span>` : id;
    }).join(', ') : '<span class="muted">—（这是根）</span>'
  }</span></div>`;
  html += `<div class="nd-row"><span class="nd-key">子节点 (${children.length})</span><span class="nd-val">${
    children.length ? children.slice(0, 8).map(id => {
      const c = findById(id); return c ? `<code>${escapeHtml(c.label)}</code> <span class="muted">[${c.kind}]</span>` : id;
    }).join('；') + (children.length > 8 ? ` <span class="muted">… 共 ${children.length}</span>` : '') : '<span class="muted">—（叶子）</span>'
  }</span></div>`;

  wrap.classList.remove('muted');
  wrap.innerHTML = html;
}

function drawBreakdown(b, selector) {
  const wrap = document.querySelector(selector);
  wrap.innerHTML = '';
  SCORE_FIELDS.forEach(([key, short]) => {
    const v = b[key];
    const row = document.createElement('div');
    row.className = 'row' + (key === 'total' ? ' total' : '');
    row.innerHTML = `<span class="label">${short}</span><span class="bar"><i style="width:0"></i></span><span>${v.toFixed(3)}</span>`;
    wrap.appendChild(row);
    setTimeout(() => { row.querySelector('i').style.width = (Math.max(0, Math.min(1, v)) * 100).toFixed(0) + '%'; }, 60);
  });
}

// ---- utils -------------------------------------------------------------------
function escapeHtml(s) {
  return String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
}

bootstrap();
