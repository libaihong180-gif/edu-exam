/* EduExam 前端单页应用：原生 JS + SVG 图表，无第三方依赖 */
(function () {
  'use strict';

  const S = {
    token: localStorage.getItem('eduexam_token') || '',
    user: JSON.parse(localStorage.getItem('eduexam_user') || 'null'),
    mode: localStorage.getItem('eduexam_mode') || 'student',
    page: 'home',
    category: '全部',
    courses: [],
    overview: null,
    papers: [],
    report: null,
    reportId: null,
    wrong: [],
    history: [],
    adminQs: [],
    paperList: [],
    questionBank: [],
    analytics: null,
    students: [],
    exam: null,
    timerId: null,
    filter: { course: '', type: '', keyword: '' },
  };

  const ICONS = {
    home: '<path d="M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    book: '<path d="M4 5a2 2 0 0 1 2-2h13v18H6a2 2 0 0 1-2-2zM9 3v18"/>',
    exam: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    chart: '<path d="M4 20V10m5 10V4m5 16v-7m5 7V8"/>',
    alert: '<path d="M12 3l10 18H2zM12 9v5m0 3h.01"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    layers: '<path d="M12 3l9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    users: '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3 2.7-5 6-5s6 2 6 5M16 6a3 3 0 0 1 0 6m1 3c2.5.5 4 2.2 4 5"/>',
    play: '<path d="M8 5v14l11-7z" fill="currentColor" stroke="none"/>',
    check: '<path d="M4 12l5 5L20 6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    edit: '<path d="M4 20h4l11-11-4-4L4 16zM14 6l4 4"/>',
    trash: '<path d="M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14"/>',
    fire: '<path d="M12 22c4 0 7-3 7-7 0-3-2-5-3-7 0 3-2 4-3 4 0-4-2-6-4-8 0 5-4 7-4 11 0 4 3 7 7 7z"/>',
    clockIcon: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  };

  function icon(name, size) {
    const s = size || 18;
    return `<svg viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ''}</svg>`;
  }
  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function $(sel) { return document.querySelector(sel); }
  function $$(sel) { return Array.from(document.querySelectorAll(sel)); }
  function fmtTime(s) {
    s = Math.max(0, Math.floor(s || 0));
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  }
  function fmtDate(v) { return v ? String(v).replace('T', ' ').slice(0, 16) : '—'; }
  function typeTag(t) {
    const map = { single: ['blue', '单选题'], multiple: ['purple', '多选题'], judge: ['green', '判断题'] };
    const [cls, text] = map[t] || map.single;
    return `<span class="tag ${cls}">${text}</span>`;
  }
  function diffTag(d) {
    const map = { easy: ['green', '简单'], medium: ['amber', '中等'], hard: ['rose', '困难'] };
    const [cls, text] = map[d] || map.medium;
    return `<span class="tag ${cls}">${text}</span>`;
  }
  function toast(msg, isError) {
    const el = $('#toast');
    el.textContent = msg;
    el.className = 'toast show' + (isError ? ' error' : '');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.className = 'toast'; }, 2400);
  }

  async function api(path, options) {
    const opt = options || {};
    const headers = { 'Content-Type': 'application/json' };
    if (S.token) headers['X-Token'] = S.token;
    const res = await fetch(path, {
      method: opt.method || 'GET',
      headers,
      body: opt.body ? JSON.stringify(opt.body) : undefined,
    });
    let data;
    try { data = await res.json(); } catch (_) { data = { error: '响应解析失败' }; }
    if (!res.ok || data.error) {
      if (data.code === 401) { logout(true); }
      throw new Error(data.error || `请求失败 (${res.status})`);
    }
    return data;
  }

  // ---------------- 登录 / 外壳 ----------------
  function showLogin(msg) {
    stopTimer();
    $('#appView').classList.add('hidden');
    $('#loginView').classList.remove('hidden');
    if (msg) $('#loginError').textContent = msg;
  }
  function saveSession(user, token) {
    S.user = user; S.token = token;
    localStorage.setItem('eduexam_user', JSON.stringify(user));
    localStorage.setItem('eduexam_token', token);
  }
  function logout(silent) {
    if (S.token && !silent) api('/api/logout', { method: 'POST' }).catch(() => {});
    S.token = ''; S.user = null; S.report = null; S.reportId = null;
    localStorage.removeItem('eduexam_token');
    localStorage.removeItem('eduexam_user');
    showLogin(silent ? '' : '已安全退出');
  }
  async function doLogin(username, password) {
    try {
      const r = await api('/api/login', { method: 'POST', body: { username, password } });
      saveSession(r.user, r.token);
      S.mode = r.user.role === 'admin' ? 'admin' : 'student';
      localStorage.setItem('eduexam_mode', S.mode);
      S.page = S.mode === 'admin' ? 'dashboard' : 'home';
      $('#loginError').textContent = '';
      $('#appView').classList.remove('hidden');
      $('#loginView').classList.add('hidden');
      await enterPage();
      toast(`欢迎回来，${r.user.name}`);
    } catch (e) { $('#loginError').textContent = e.message; }
  }
  function bindLogin() {
    $('#loginBtn').onclick = () => doLogin($('#username').value.trim(), $('#password').value.trim());
    $('#quickStudent').onclick = () => doLogin('student01', '123456');
    $('#quickAdmin').onclick = () => doLogin('admin', '123456');
    $('#password').onkeydown = (e) => { if (e.key === 'Enter') $('#loginBtn').click(); };
  }

  const MENUS = {
    student: [
      ['home', '学习首页', 'home'], ['courses', '课程中心', 'book'], ['exams', '在线考试', 'exam'],
      ['report', '成绩报告', 'chart'], ['wrong', '错题本', 'alert'], ['history', '考试记录', 'clock'],
    ],
    admin: [
      ['dashboard', '数据概览', 'grid'], ['questions', '题库管理', 'list'], ['examPapers', '组卷管理', 'layers'],
      ['analytics', '成绩分析', 'chart'], ['students', '学员管理', 'users'],
    ],
  };

  function renderShell() {
    if (!S.user) return;
    const u = S.user;
    $('#userChip').innerHTML = `<span class="user-avatar ${u.role === 'admin' ? 'admin' : ''}">${esc(u.name.slice(0, 1))}</span>
      <span>${esc(u.name)}</span><span class="role-tag ${u.role === 'admin' ? 'admin' : ''}">${u.role === 'admin' ? '管理员' : '学员'}</span>`;
    $$('#modeSwitch button').forEach((b) => b.classList.toggle('active', b.dataset.mode === S.mode));
    const menu = MENUS[S.mode];
    $('#sidebar').innerHTML = `<div class="side-label">${S.mode === 'admin' ? '教务管理' : '我的学习'}</div>` +
      menu.map(([page, label, ico]) => `<button class="nav-item ${S.page === page ? 'active' : ''}" data-page="${page}">
        ${icon(ico)}<span>${label}</span>${page === 'wrong' && S.overview && S.overview.wrong_count ? `<span class="badge">${S.overview.wrong_count}</span>` : ''}</button>`).join('') +
      `<div class="side-tip"><b>${S.mode === 'admin' ? '管理端工作台' : '祝你学习顺利'}</b>
        <p>${S.mode === 'admin' ? '题库、试卷、成绩与学员数据统一管理，所有操作实时持久化。' : '坚持学习与测评，薄弱知识点会同步沉淀到错题本，助你高效提分。'}</p></div>`;
    $$('#sidebar .nav-item').forEach((b) => { b.onclick = () => go(b.dataset.page); });
    $$('#modeSwitch button').forEach((b) => {
      b.onclick = () => switchMode(b.dataset.mode);
    });
    $('#logoutBtn').onclick = () => logout();
  }

  function switchMode(mode) {
    if (mode === S.mode) return;
    if (mode === 'admin' && S.user.role !== 'admin') {
      toast('需要管理员权限，请使用 admin 账号登录', true);
      return;
    }
    S.mode = mode;
    localStorage.setItem('eduexam_mode', mode);
    S.page = mode === 'admin' ? 'dashboard' : 'home';
    stopTimer(); S.exam = null;
    toast(mode === 'admin' ? '已切换至管理端' : '已切换至学员端');
    enterPage();
  }

  async function go(page) {
    stopTimer();
    S.exam = null;
    restoreShellStyles();
    S.page = page;
    await enterPage();
    window.scrollTo(0, 0);
  }
  async function enterPage() {
    renderShell();
    try {
      switch (S.page) {
        case 'home': await renderHome(); break;
        case 'courses': await renderCourses(); break;
        case 'course': await renderCourseDetail(); break;
        case 'exams': await renderExamCenter(); break;
        case 'taking': renderExamView(); break;
        case 'report': await renderReport(); break;
        case 'wrong': await renderWrong(); break;
        case 'history': await renderHistory(); break;
        case 'dashboard': await renderDashboard(); break;
        case 'questions': await renderQuestions(); break;
        case 'examPapers': await renderPapers(); break;
        case 'analytics': await renderAnalytics(); break;
        case 'students': await renderStudents(); break;
      }
    } catch (e) {
      $('#main').innerHTML = `<div class="card card-pad"><div class="empty"><b>页面加载失败</b>${esc(e.message)}</div></div>`;
      toast(e.message, true);
    }
  }

  // ---------------- 通用图表（手绘 SVG） ----------------
  function ringSvg(percent, color, size, label) {
    const r = (size - 18) / 2, c = 2 * Math.PI * r;
    const off = c * (1 - Math.max(0, Math.min(100, percent)) / 100);
    return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
      <circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="#eaf1f7" stroke-width="12"/>
      <circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="${color}" stroke-width="12"
        stroke-linecap="round" stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}"
        transform="rotate(-90 ${size/2} ${size/2})"/>
      <text x="${size/2}" y="${size/2 + 4}" text-anchor="middle" font-size="15" font-weight="700" fill="#334155">${label == null ? percent + '%' : esc(label)}</text>
    </svg>`;
  }
  function radarSvg(points) {
    const pts = points.slice(0, 6);
    if (pts.length < 3) return `<div class="empty">知识点数据不足</div>`;
    const size = 320, cx = size / 2, cy = 152, R = 112, n = pts.length;
    const coord = (i, ratio) => {
      const a = -Math.PI / 2 + i * 2 * Math.PI / n;
      return [cx + Math.cos(a) * R * ratio, cy + Math.sin(a) * R * ratio];
    };
    let grid = '';
    [0.25, 0.5, 0.75, 1].forEach((ratio) => {
      const p = pts.map((_, i) => coord(i, ratio).map((x) => x.toFixed(1)).join(',')).join(' ');
      grid += `<polygon points="${p}" fill="none" stroke="#e2eaf2" stroke-width="1"/>`;
    });
    pts.forEach((_, i) => {
      const [x, y] = coord(i, 1);
      grid += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="#e8eef5"/>`;
    });
    const poly = pts.map((p, i) => coord(i, Math.max(0.04, p.mastery / 100)).map((x) => x.toFixed(1)).join(',')).join(' ');
    const dots = pts.map((p, i) => {
      const [x, y] = coord(i, Math.max(0.04, p.mastery / 100));
      return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.5" fill="#0ea5e9" stroke="#fff" stroke-width="1.5"/>`;
    }).join('');
    const labels = pts.map((p, i) => {
      const [x, y] = coord(i, 1.24);
      const anchor = x < cx - 10 ? 'end' : x > cx + 10 ? 'start' : 'middle';
      const name = p.knowledge.length > 7 ? p.knowledge.slice(0, 7) + '…' : p.knowledge;
      return `<text x="${x.toFixed(1)}" y="${(y + 4).toFixed(1)}" text-anchor="${anchor}" font-size="11" fill="#64748b">${esc(name)}</text>`;
    }).join('');
    return `<svg class="radar-svg" width="100%" height="320" viewBox="0 0 ${size} 320">
      ${grid}<polygon points="${poly}" fill="rgba(14,165,233,.2)" stroke="#0ea5e9" stroke-width="2"/>${dots}${labels}
    </svg>`;
  }
  function histogramSvg(bins) {
    const max = Math.max(1, ...bins.map((b) => b.count));
    const W = 640, H = 240, left = 40, bottom = 34, bw = 66, gap = (W - left * 2 - bins.length * bw) / (bins.length - 1);
    let bars = '';
    bins.forEach((b, i) => {
      const h = Math.round(b.count / max * 150);
      const x = left + i * (bw + gap), y = 178 - h;
      const color = i === 0 ? '#f87171' : i === 1 ? '#fbbf24' : i === 2 ? '#38bdf8' : i === 3 ? '#14b8a6' : '#0ea5e9';
      bars += `<rect x="${x}" y="${y}" width="${bw}" height="${Math.max(h, 2)}" rx="6" fill="${color}" opacity=".9"/>
        <text x="${x + bw/2}" y="${y - 7}" text-anchor="middle" font-size="12" font-weight="700" fill="#334155">${b.count}</text>
        <text x="${x + bw/2}" y="202" text-anchor="middle" font-size="11" fill="#64748b">${b.label}</text>`;
    });
    let guides = '';
    [0, 50, 100, 150].forEach((v) => {
      const y = 178 - v;
      guides += `<line x1="${left-8}" y1="${y}" x2="${W-left}" y2="${y}" stroke="#edf2f7"/>
        <text x="${left-14}" y="${y+4}" text-anchor="end" font-size="10" fill="#94a3b8">${Math.round(v/max*max)}</text>`;
    });
    return `<svg width="100%" height="${H}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">${guides}${bars}</svg>`;
  }

  // ---------------- 学员端：首页 ----------------
  function courseCard(c, compact) {
    return `<div class="card course-card" data-id="${c.id}">
      <div class="course-cover" style="background:linear-gradient(120deg,${esc(c.color)},${esc(c.color)}cc)">
        <div class="course-code">${esc(c.icon)}</div><span class="course-category">${esc(c.category)}</span>
      </div>
      <div class="course-body">
        <h3>${esc(c.title)}</h3><p>${esc(c.description)}</p>
        <div class="course-meta"><span>${esc(c.teacher)} 讲师</span><span>${c.lessons} 章节</span><span>${c.hours} 课时</span></div>
        <div class="progress-label"><span>学习进度</span><b>${c.progress.percent}%</b></div>
        <div class="progress-track"><div class="progress-fill" style="width:${c.progress.percent}%"></div></div>
        <div class="course-foot"><span class="tag ${c.progress.percent === 100 ? 'green' : 'blue'}">${c.level}</span>
          <button class="btn btn-primary btn-sm" data-action="viewCourse" data-id="${c.id}">${compact ? '继续学习' : '查看详情'}${icon('play', 13)}</button></div>
      </div></div>`;
  }
  async function renderHome() {
    const [cards, ov] = await Promise.all([api('/api/courses'), api('/api/overview')]);
    S.courses = cards.items; S.overview = ov;
    const hour = new Date().getHours();
    const greet = hour < 11 ? '早上好' : hour < 14 ? '中午好' : hour < 18 ? '下午好' : '晚上好';
    const learning = cards.items.filter((c) => c.progress.done > 0).slice(0, 2);
    const recommend = cards.items.slice(0, 3);
    $('#main').innerHTML = `
      <div class="hero"><span class="hero-badge">EduExam 学习中心</span>
        <h2>${greet}，${esc(S.user.name)}！</h2>
        <p>把每一次练习都变成看得见的进步。继续你的课程学习，或用一套测评检验近期成果。</p>
        <div class="hero-actions"><button class="btn btn-white btn-lg" data-page="courses">继续学习 ${icon('play', 15)}</button>
          <button class="btn btn-ghost btn-lg" data-page="exams">参加在线考试</button></div>
      </div>
      <div class="grid grid-4 mt-20">
        ${statCard('blue', 'book', ov.courses, '在学课程', '门')}
        ${statCard('green', 'check', ov.chapter_percent + '%', '章节完成率', '')}
        ${statCard('purple', 'exam', ov.exam_count, '已完成考试', '次')}
        ${statCard('amber', 'chart', ov.avg_score, '平均成绩', '分')}
      </div>
      <div class="grid grid-2 mt-20">
        <div><div class="page-head"><div><div class="page-title" style="font-size:18px">继续学习</div><div class="page-desc">从上次停下的地方接着走</div></div>
          <button class="btn btn-ghost btn-sm" data-page="courses">全部课程</button></div>
          <div class="grid grid-2">${learning.length ? learning.map((c) => courseCard(c, true)).join('') : cards.items.slice(0, 2).map((c) => courseCard(c)).join('')}</div></div>
        <div><div class="page-head"><div><div class="page-title" style="font-size:18px">最近成绩</div><div class="page-desc">最近的考试表现与通过情况</div></div>
          <button class="btn btn-ghost btn-sm" data-page="history">全部记录</button></div>
          <div class="card card-pad">${ov.recent_exams.length ? ov.recent_exams.map((e) => `
            <div class="list-item"><span class="mini-icon" style="${e.score >= 60 ? '' : 'background:#fee2e2;color:#ef4444'}">${e.score}</span>
              <div style="flex:1;min-width:0"><b style="font-size:13px">${esc(e.paper_title)}</b>
                <div class="light" style="font-size:11px">${fmtDate(e.submitted_at)} · 答对 ${e.correct_count}/${e.total_count} 题</div></div>
              <span class="tag ${e.score >= 60 ? 'green' : 'rose'}">${e.score >= 60 ? '已通过' : '未通过'}</span></div>`).join('')
            : '<div class="empty"><b>暂无考试记录</b>去在线考试开启第一次测评吧</div>'}</div></div>
      </div>
      <div class="page-head mt-24"><div><div class="page-title" style="font-size:18px">为你推荐</div><div class="page-desc">根据当前学习方向精选的热门课程</div></div></div>
      <div class="grid grid-3">${recommend.map((c) => courseCard(c)).join('')}</div>`;
    bindPageLinks();
  }
  function statCard(color, ico, value, label, unit) {
    return `<div class="card stat-card"><div class="stat-icon ${color}">${icon(ico, 23)}</div>
      <div><div class="stat-label">${label}</div><div class="stat-value">${esc(value)}<small>${unit}</small></div></div></div>`;
  }
  function bindPageLinks() {
    $$('[data-page]').forEach((el) => {
      if (el.dataset.bound) return;
      el.dataset.bound = '1';
      el.onclick = () => go(el.dataset.page);
    });
    $$('[data-action="viewCourse"]').forEach((el) => {
      el.onclick = () => { S.courseId = +el.dataset.id; go('course'); };
    });
  }

  // ---------------- 学员端：课程中心 / 详情 ----------------
  async function renderCourses() {
    const r = await api('/api/courses?category=' + encodeURIComponent(S.category));
    S.courses = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">课程中心</div><div class="page-desc">${r.items.length} 门课程 · 按方向筛选，记录每一步学习进度</div></div></div>
      <div class="card card-pad"><div class="filter-row">${r.categories.map((c) => `
        <button class="filter-chip ${c === S.category ? 'active' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('')}</div></div>
      <div class="grid grid-3 mt-20">${r.items.map((c) => courseCard(c)).join('')}</div>`;
    $$('[data-cat]').forEach((b) => { b.onclick = () => { S.category = b.dataset.cat; renderCourses(); }; });
    bindPageLinks();
  }
  async function renderCourseDetail() {
    const cid = S.courseId || 1;
    const r = await api(`/api/courses/${cid}`);
    const c = r.course;
    const pct = c.progress.percent;
    $('#main').innerHTML = `
      <div class="detail-hero" style="background:linear-gradient(115deg,${esc(c.color)},${esc(c.color)}bb)">
        <span class="tag" style="background:rgba(255,255,255,.22);color:#fff">${esc(c.category)} · ${esc(c.level)}</span>
        <h2 style="font-size:27px;margin-top:12px">${esc(c.title)}</h2>
        <p style="opacity:.92;margin-top:8px">${esc(c.description)}</p>
        <div class="flex" style="margin-top:16px;font-size:12px;opacity:.92"><span>${esc(c.teacher)} 讲师</span><span>·</span><span>${c.lessons} 章节</span><span>·</span><span>${c.hours} 课时</span></div>
      </div>
      <div class="grid grid-2 mt-20" style="grid-template-columns:1.25fr 1fr">
        <div><div class="card card-pad"><div class="video-ph">
          <div style="position:relative;z-index:2"><div class="video-play">${icon('play', 26)}</div>
            <p style="margin-top:14px;font-size:13px;opacity:.85">课程视频预览 · ${esc(c.title)}</p></div>
        </div>
        <div class="page-head mt-20" style="margin-bottom:12px"><div><div class="page-title" style="font-size:18px">课程章节</div>
          <div class="page-desc">点击“开始学习”标记完成，进度将同步到学习首页</div></div></div>
        ${c.chapters.map((ch, i) => {
          const done = c.completed.includes(ch.id);
          return `<div class="chapter-item"><span class="chapter-num ${done ? 'done' : ''}">${done ? '✓' : i + 1}</span>
            <span class="play-icon">${icon('play', 15)}</span>
            <div style="flex:1"><b style="font-size:13.5px">第 ${i + 1} 章 · ${esc(ch.title)}</b>
              <div class="light" style="font-size:11.5px">视频课件 · ${ch.duration} 分钟${done ? ' · 已完成' : ''}</div></div>
            <button class="btn ${done ? 'btn-ghost' : 'btn-primary'} btn-sm" data-action="startLearn" data-id="${ch.id}" ${done ? 'disabled' : ''}>${done ? '已完成' : '开始学习'}</button></div>`;
        }).join('')}</div></div>
        <div><div class="card card-pad"><h3 style="font-size:16px">学习进度</h3>
          <div style="text-align:center;padding:18px 0 8px">${ringSvg(pct, '#0ea5e9', 170, pct + '%')}
            <div class="muted" style="font-size:12px">已完成 ${c.progress.done} / ${c.progress.total} 个章节</div></div>
          <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>
          <div class="tag blue mt-16">${esc(c.tags.join(' · '))}</div>
        </div>
        <div class="card card-pad mt-16"><h3 style="font-size:16px">配套测评</h3>
          <p class="muted" style="font-size:12px;margin:6px 0 14px">学完课程后参加测评，检验知识掌握程度。</p>
          ${c.papers.length ? c.papers.map((p) => `<div class="list-item"><span class="mini-icon">${icon('exam', 17)}</span>
            <div style="flex:1"><b style="font-size:13px">${esc(p.title)}</b>
              <div class="light" style="font-size:11px">${p.question_count} 题 · ${p.duration_min} 分钟</div></div>
            <button class="btn btn-teal btn-sm" data-action="startPaper" data-id="${p.id}">去考试</button></div>`).join('')
            : '<div class="empty">暂无已发布试卷</div>'}
        </div></div>
      </div>`;
    $$('[data-action="startLearn"]').forEach((b) => {
      b.onclick = async () => {
        await api('/api/progress', { method: 'POST', body: { course_id: cid, chapter_id: +b.dataset.id, completed: true } });
        toast('章节已完成，学习进度已更新');
        renderCourseDetail();
      };
    });
    $$('[data-action="startPaper"]').forEach((b) => { b.onclick = () => startPaper(+b.dataset.id); });
    bindPageLinks();
  }

  // ---------------- 在线考试 ----------------
  async function renderExamCenter() {
    const r = await api('/api/papers');
    S.papers = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">在线考试</div><div class="page-desc">选择一套试卷开始测评，答题过程支持标记、答题卡与自动计时</div></div>
        <button class="btn btn-ghost" data-page="history">查看考试记录</button></div>
      <div class="card card-pad" style="border-left:3px solid var(--primary)">
        <b>考试须知</b><p class="muted" style="font-size:12.5px;margin-top:5px">
        单选题、多选题与判断题混合组卷；每题 10 分，多选题漏选或错选均不得分；时间到自动交卷；交卷后自动生成成绩报告与错题记录。</p></div>
      <div class="grid grid-3 mt-20">${r.items.map((p) => `
        <div class="card card-pad"><div class="spread"><span class="tag blue">${esc(p.course_title)}</span>
          <span class="tag ${p.status === 'published' ? 'green' : ''}">${p.status === 'published' ? '已发布' : '已下线'}</span></div>
          <h3 style="font-size:16px;margin-top:12px">${esc(p.title)}</h3>
          <p class="muted" style="font-size:12px;margin:8px 0 16px;min-height:38px">${esc(p.description)}</p>
          <div class="flex" style="font-size:12px;color:var(--muted)"><span>${icon('list', 14)} ${p.question_count} 题</span>
            <span>${icon('clock', 14)} ${p.duration_min} 分钟</span><span>满分 ${p.total_score}</span></div>
          <button class="btn btn-primary btn-block mt-16" data-action="startPaper" data-id="${p.id}">开始考试</button>
        </div>`).join('')}</div>`;
    $$('[data-action="startPaper"]').forEach((b) => { b.onclick = () => startPaper(+b.dataset.id); });
    bindPageLinks();
  }
  async function startPaper(pid) {
    try {
      const r = await api('/api/exams/start', { method: 'POST', body: { paper_id: pid } });
      const e = r.exam;
      S.exam = {
        id: e.id, paperId: pid, title: e.paper_title, questions: e.questions,
        answers: e.answers || {}, marked: {}, idx: 0,
        duration: e.duration_min || e.paper?.duration_min || 30,
        elapsed: 0, startedAt: Date.now(),
      };
      toast(e.status === 'ongoing' && Object.keys(S.exam.answers).length ? '已恢复上次未完成的考试' : '考试已开始，请认真作答');
      S.page = 'taking';
      renderShell();
      renderExamView();
      window.scrollTo(0, 0);
      S.timerId = setInterval(tickTimer, 1000);
    } catch (e) { toast(e.message, true); }
  }
  function stopTimer() {
    if (S.timerId) { clearInterval(S.timerId); S.timerId = null; }
    if (S.exam && S.exam.elapsed > 0) {
      api(`/api/exams/${S.exam.id}/save`, { method: 'POST', body: { answers: S.exam.answers } }).catch(() => {});
    }
  }
  function tickTimer() {
    if (!S.exam) return;
    S.exam.elapsed += 1;
    const remain = S.exam.duration * 60 - S.exam.elapsed;
    const el = $('#examTimer');
    if (el) {
      el.textContent = fmtTime(remain);
      el.classList.toggle('warn', remain < 300);
    }
    if (remain <= 0) { stopTimer(); doSubmit(true); }
  }
  function renderExamView() {
    $('#sidebar').classList.add('hidden');
    $('.layout').style.minHeight = 'calc(100vh - 66px)';
    $('#main').style.paddingTop = '20px';
    $('#main').innerHTML = `
      <div class="exam-top"><div><h2>${esc(S.exam.title)}</h2>
        <div class="muted" style="font-size:12px">共 ${S.exam.questions.length} 题 · 每题 10 分 · 请在规定时间内完成</div></div>
        <div class="flex"><div class="timer" id="examTimer">${fmtTime(S.exam.duration * 60 - S.exam.elapsed)}</div>
          <button class="btn btn-ghost" data-action="exitExam">退出</button></div></div>
      <div class="exam-progress"><div id="examProgressBar" style="width:0%"></div></div>
      <div class="exam-layout">
        <div class="card exam-question" id="qArea"></div>
        <div class="card sheet" id="sheetBox"></div>
      </div>`;
    $$('[data-action="exitExam"]').forEach((b) => {
      b.onclick = () => {
        if (confirm('退出后本次作答进度将保存，下次可从考试中心继续。确定退出吗？')) go('exams');
      };
    });
    renderExamQuestion();
    renderSheet();
  }
  function restoreShellStyles() {
    $('#sidebar').classList.remove('hidden');
    $('#main').style.paddingTop = '';
  }
  function renderExamQuestion() {
    const e = S.exam, q = e.questions[e.idx], n = e.questions.length;
    const chosen = e.answers[String(q.id)] || [];
    const marked = !!e.marked[q.id];
    const answered = Object.keys(e.answers).filter((k) => (e.answers[k] || []).length).length;
    $('#examProgressBar').style.width = (answered / n * 100) + '%';
    $('#qArea').innerHTML = `
      <div class="q-type-line"><span class="q-index">第 ${e.idx + 1} / ${n} 题</span>${typeTag(q.type)}
        ${diffTag(q.difficulty)}<span class="tag">知识点：${esc(q.knowledge)}</span>
        <button class="btn btn-sm ${marked ? 'mark-btn on' : 'btn-ghost'}" data-action="mark" style="margin-left:auto">${marked ? '已标记' : '标记本题'}</button></div>
      <div class="q-stem">${esc(q.stem)}</div>
      ${q.type === 'multiple' ? '<div class="light" style="font-size:12px;margin:-10px 0 14px">多选题：请选择所有正确答案</div>' : ''}
      <div class="option-list">${q.options.map((o) => `
        <div class="option ${chosen.includes(o.key) ? 'selected' : ''}" data-action="pick" data-key="${esc(o.key)}">
          <span class="option-key">${esc(o.key)}</span><span>${esc(o.text)}</span>
          ${chosen.includes(o.key) ? `<span style="margin-left:auto;color:var(--primary)">${icon('check', 16)}</span>` : ''}</div>`).join('')}</div>
      <div class="exam-nav"><button class="btn btn-ghost" data-action="prev" ${e.idx === 0 ? 'disabled' : ''}>上一题</button>
        <span class="muted" style="font-size:12px">已作答 ${answered} / ${n} 题</span>
        <div class="flex">${e.idx === n - 1 ? '<button class="btn btn-primary" data-action="submit">交卷</button>'
          : '<button class="btn btn-primary" data-action="next">下一题</button>'}</div></div>`;
    $$('#qArea [data-action="pick"]').forEach((el) => { el.onclick = () => pickOption(el.dataset.key); });
    $('#qArea [data-action="prev"]').onclick = () => { e.idx--; renderExamQuestion(); renderSheet(); };
    $('#qArea [data-action="next"]').onclick = () => { e.idx++; renderExamQuestion(); renderSheet(); };
    $('#qArea [data-action="mark"]').onclick = () => { e.marked[q.id] = !e.marked[q.id]; renderExamQuestion(); renderSheet(); };
    const submitBtn = $('#qArea [data-action="submit"]');
    if (submitBtn) submitBtn.onclick = () => confirmSubmit();
  }
  function pickOption(key) {
    const e = S.exam, q = e.questions[e.idx];
    const cur = e.answers[String(q.id)] || [];
    if (q.type === 'multiple') {
      e.answers[String(q.id)] = cur.includes(key) ? cur.filter((k) => k !== key) : [...cur, key].sort();
    } else {
      e.answers[String(q.id)] = [key];
    }
    renderExamQuestion(); renderSheet();
  }
  function renderSheet() {
    const e = S.exam, n = e.questions.length;
    $('#sheetBox').innerHTML = `<h3>答题卡</h3><p class="light" style="font-size:11.5px">点击题号快速跳转</p>
      <div class="sheet-grid">${e.questions.map((q, i) => {
        const ans = e.answers[String(q.id)] || [];
        return `<button class="sheet-btn ${ans.length ? 'answered' : ''} ${i === e.idx ? 'current' : ''} ${e.marked[q.id] ? 'marked' : ''}"
          data-action="jump" data-i="${i}">${i + 1}</button>`;
      }).join('')}</div>
      <div class="sheet-legend"><span><i class="legend-dot"></i>未作答</span><span><i class="legend-dot a"></i>已作答</span>
        <span><i class="legend-dot m"></i>已标记</span></div>
      <button class="btn btn-primary btn-block mt-16" data-action="submit">交卷并查看成绩</button>
      <p class="light" style="font-size:11px;text-align:center;margin-top:10px">剩余时间结束后将自动交卷</p>`;
    $$('#sheetBox [data-action="jump"]').forEach((b) => {
      b.onclick = () => { e.idx = +b.dataset.i; renderExamQuestion(); renderSheet(); };
    });
    $('#sheetBox [data-action="submit"]').onclick = () => confirmSubmit();
  }
  function confirmSubmit() {
    const answered = Object.values(S.exam.answers).filter((a) => a && a.length).length;
    const total = S.exam.questions.length;
    const msg = answered < total ? `还有 ${total - answered} 题未作答，确定交卷吗？` : '确定提交试卷并查看成绩报告吗？';
    openModal('提交试卷', `<p style="font-size:14px;line-height:1.8">${esc(msg)}</p>
      <p class="muted" style="font-size:12.5px">交卷后将自动生成成绩、知识点分析与错题记录，且不可再修改答案。</p>`,
      '<button class="btn btn-ghost" data-action="closeModal">再检查一下</button><button class="btn btn-primary" id="confirmSubmitBtn">确认交卷</button>');
    $('#confirmSubmitBtn').onclick = () => { closeModal(); doSubmit(false); };
  }
  async function doSubmit(auto) {
    if (!S.exam) return;
    const e = S.exam;
    stopTimer();
    try {
      const r = await api(`/api/exams/${e.id}/submit`, {
        method: 'POST', body: { answers: e.answers, elapsed_sec: e.elapsed },
      });
      S.report = r.report; S.reportId = e.id; S.exam = null;
      restoreShellStyles();
      if (auto) toast('考试时间到，已自动交卷');
      go('report');
    } catch (err) { toast(err.message, true); }
  }

  // ---------------- 成绩报告 ----------------
  async function renderReport() {
    restoreShellStyles();
    let report = S.report;
    if (!report) {
      let id = S.reportId;
      if (!id) {
        const h = await api('/api/exams/history');
        if (!h.items.length) {
          $('#main').innerHTML = `<div class="card card-pad"><div class="empty"><b>暂无成绩报告</b>
            先去参加一场考试，交卷后即可查看完整的成绩分析。</div>
            <div style="text-align:center"><button class="btn btn-primary" data-page="exams">去参加考试</button></div></div>`;
          bindPageLinks(); return;
        }
        id = h.items[0].id;
      }
      report = (await api(`/api/exams/${id}/report`)).report;
      S.report = report; S.reportId = id;
    }
    const r = report;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">成绩报告</div>
        <div class="page-desc">${esc(r.paper.title)} · 交卷时间 ${fmtDate(r.exam.submitted_at)}</div></div>
        <div class="flex"><button class="btn btn-ghost" data-page="history">历史记录</button>
          <button class="btn btn-primary" data-page="exams">再考一套</button></div></div>
      <div class="card score-hero">
        <div class="score-ring">${ringSvg(Math.round(r.score * 100 / r.total_score), r.passed ? '#14b8a6' : '#f59e0b', 176, '')}
          <div class="score-num">${r.score}<small> / ${r.total_score}</small></div></div>
        <div><div class="tag ${r.passed ? 'green' : 'rose'}" style="font-size:12px;padding:5px 14px">${r.passed ? '恭喜通过本次测评' : '未达到及格线，继续加油'}</div>
          <h3 style="font-size:21px;margin:12px 0 6px">${r.passed ? '表现不错，保持节奏！' : '查漏补缺，下次一定行！'}</h3>
          <p class="muted" style="font-size:13px">本套试卷共 ${r.total_count} 题，答对 ${r.correct_count} 题，及格线 ${r.pass_score} 分。下面的分析帮你定位薄弱环节。</p>
          <div class="score-metrics">
            <div class="metric"><b>${r.score}</b><span>总分</span></div>
            <div class="metric"><b>${r.accuracy}%</b><span>正确率</span></div>
            <div class="metric"><b>${r.correct_count}/${r.total_count}</b><span>答对题数</span></div>
          </div></div>
      </div>
      <div class="grid grid-2 mt-20">
        <div class="card"><div class="card-head"><h3>知识点掌握度雷达图</h3><span class="sub">越靠外掌握越好</span></div>
          <div class="chart-box">${radarSvg(r.weak_points.map((w) => ({ knowledge: w.knowledge, mastery: w.mastery })))}</div></div>
        <div class="card"><div class="card-head"><h3>薄弱环节分析</h3><span class="sub">按掌握度升序</span></div>
          <div class="card-pad">${r.weak_points.slice(0, 6).map((w) => {
            const color = w.mastery >= 80 ? '#14b8a6' : w.mastery >= 60 ? '#0ea5e9' : '#f59e0b';
            return `<div class="bar-row"><span class="bar-label">${esc(w.knowledge)}</span>
              <span class="bar-track"><span class="bar-fill" style="display:block;width:${w.mastery}%;background:${color}"></span></span>
              <span class="bar-value">${w.mastery}%</span></div>`;
          }).join('')}
          <div class="tag amber mt-16">建议优先复习：${esc(r.weak_points[0] ? r.weak_points[0].knowledge : '全部知识点')}</div>
          <div class="flex mt-16"><button class="btn btn-ghost btn-sm" data-page="wrong">前往错题本巩固</button></div></div></div>
      </div>
      <div class="page-head mt-24"><div><div class="page-title" style="font-size:18px">逐题解析</div>
        <div class="page-desc">查看每道题的答案与详细解析</div></div></div>
      ${r.details.map((d, i) => {
        const q = d.question;
        const label = (keys) => keys.map((k) => {
          const o = q.options.find((x) => x.key === k);
          return o ? `${o.key}. ${o.text}` : k;
        }).join('；');
        return `<div class="card q-review"><div class="spread"><div class="flex">${typeTag(q.type)}
          <b>第 ${i + 1} 题</b><span class="tag">${esc(q.knowledge)}</span></div>
          <span class="tag-pill ${d.correct ? 'tag green' : 'tag rose'}">${d.correct ? '答对 +10 分' : '答错 0 分'}</span></div>
          <div class="stem">${esc(q.stem)}</div>
          <div class="answer-line">你的答案：<b>${d.my_answer.length ? esc(label(d.my_answer)) : '未作答'}</b></div>
          <div class="answer-line">正确答案：<b style="color:#15803d">${esc(label(q.answer))}</b></div>
          <div class="answer-line">解析：${esc(q.analysis)}</div></div>`;
      }).join('')}`;
    bindPageLinks();
  }

  // ---------------- 错题本 / 考试记录 ----------------
  async function renderWrong() {
    const r = await api('/api/wrong');
    S.wrong = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">错题本</div>
        <div class="page-desc">共 ${r.items.filter((w) => !w.resolved).length} 道待巩固错题 · 来自每次交卷的自动收集</div></div>
        <button class="btn btn-ghost" data-page="report">查看成绩报告</button></div>
      ${r.items.length ? r.items.map((w, i) => `
        <div class="card card-pad wrong-item" style="margin-bottom:12px"><div class="spread">
          <div class="flex">${typeTag(w.type)}<span class="tag">${esc(w.knowledge)}</span>
            ${w.resolved ? '<span class="tag green">已掌握</span>' : '<span class="tag amber">待巩固</span>'}</div>
          <span class="light" style="font-size:11px">来自：${esc(w.paper_title)}</span></div>
          <div style="font-weight:600;margin:10px 0;line-height:1.7">${i + 1}. ${esc(w.stem)}</div>
          <div class="answer-line">正确答案：<b style="color:#15803d">${esc(w.answer.join('、'))}</b></div>
          <div class="flex mt-16"><button class="btn btn-primary btn-sm" data-action="redo" data-id="${w.id}">重做巩固</button>
            <button class="btn btn-danger btn-sm" data-action="removeWrong" data-id="${w.id}">移除</button></div>
        </div>`).join('')
        : '<div class="card card-pad"><div class="empty"><b>错题本是空的</b>参加考试后，答错的题目会自动收集到这里</div></div>'}`;
    $$('[data-action="redo"]').forEach((b) => { b.onclick = () => openRedo(+b.dataset.id); });
    $$('[data-action="removeWrong"]').forEach((b) => {
      b.onclick = async () => { await api('/api/wrong/' + b.dataset.id, { method: 'DELETE' }); toast('已从错题本移除'); renderWrong(); };
    });
    bindPageLinks();
  }
  function openRedo(wid) {
    const w = S.wrong.find((x) => x.id === wid);
    if (!w) return;
    let chosen = [];
    openModal('错题重做', `<div class="flex" style="margin-bottom:10px">${typeTag(w.type)}<span class="tag">${esc(w.knowledge)}</span></div>
      <div style="font-weight:600;line-height:1.7;margin-bottom:16px">${esc(w.stem)}</div>
      <div class="option-list" id="redoOptions">${w.options.map((o) => `<div class="option" data-key="${esc(o.key)}">
        <span class="option-key">${esc(o.key)}</span><span>${esc(o.text)}</span></div>`).join('')}</div>
      <div id="redoResult" class="mt-16"></div>`,
      '<button class="btn btn-ghost" data-action="closeModal">关闭</button><button class="btn btn-primary" id="checkRedo">提交答案</button>', true);
    $$('#redoOptions .option').forEach((el) => {
      el.onclick = () => {
        const key = el.dataset.key;
        if (w.type === 'multiple') {
          chosen = chosen.includes(key) ? chosen.filter((k) => k !== key) : [...chosen, key].sort();
        } else chosen = [key];
        $$('#redoOptions .option').forEach((x) => x.classList.toggle('selected', chosen.includes(x.dataset.key)));
      };
    });
    $('#checkRedo').onclick = async () => {
      if (!chosen.length) return toast('请先选择答案', true);
      const r = await api(`/api/wrong/${wid}/check`, { method: 'POST', body: { answer: chosen } });
      $('#redoResult').innerHTML = `<div class="answer-line">${r.correct ? '回答正确，已掌握该知识点！' : '答案错误，再想一想。'}
        正确答案：<b style="color:#15803d">${esc(r.answer.join('、'))}</b><br>解析：${esc(r.analysis)}</div>`;
      if (r.correct) {
        $('#checkRedo').textContent = '已掌握，移除错题';
        $('#checkRedo').onclick = async () => {
          await api('/api/wrong/' + wid, { method: 'DELETE' });
          closeModal(); toast('已移除该错题'); renderWrong();
        };
      }
    };
  }
  async function renderHistory() {
    const r = await api('/api/exams/history');
    S.history = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">考试记录</div><div class="page-desc">共 ${r.items.length} 场已完成考试</div></div>
        <button class="btn btn-primary" data-page="exams">参加新考试</button></div>
      <div class="card table-wrap">${r.items.length ? `<table><thead><tr><th>试卷名称</th><th>提交时间</th><th>得分</th><th>正确率</th><th>用时</th><th>结果</th><th>操作</th></tr></thead>
        <tbody>${r.items.map((e) => `<tr><td class="table-title">${esc(e.paper_title)}</td><td class="muted">${fmtDate(e.submitted_at)}</td>
          <td><b style="font-size:15px;color:${e.score >= 60 ? '#0f172a' : '#ef4444'}">${e.score}</b><span class="light"> / ${e.total_score}</span></td>
          <td>${e.accuracy}%</td><td class="muted">${fmtTime(e.elapsed_sec)}</td>
          <td><span class="tag ${e.score >= 60 ? 'green' : 'rose'}">${e.score >= 60 ? '通过' : '未通过'}</span></td>
          <td><button class="btn btn-ghost btn-sm" data-action="viewReport" data-id="${e.id}">查看报告</button></td></tr>`).join('')}</tbody></table>`
        : '<div class="empty"><b>暂无考试记录</b>完成一场考试后，记录会显示在这里</div>'}</div>`;
    $$('[data-action="viewReport"]').forEach((b) => {
      b.onclick = () => { S.report = null; S.reportId = +b.dataset.id; go('report'); };
    });
    bindPageLinks();
  }

  // ---------------- 管理端 ----------------
  async function renderDashboard() {
    const o = await api('/api/admin/overview');
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">数据概览</div><div class="page-desc">教务管理后台 · 平台核心数据一览</div></div>
        <span class="tag blue">管理员 · ${esc(S.user.name)}</span></div>
      <div class="grid grid-3">
        ${statCard('blue', 'users', o.users, '注册学员', '人')}
        ${statCard('green', 'book', o.courses, '在线课程', '门')}
        ${statCard('purple', 'list', o.questions, '题库题目', '道')}
        ${statCard('amber', 'layers', o.papers, '试卷数量', '套')}
        ${statCard('blue', 'exam', o.exams, '考试记录', '场')}
        ${statCard('rose', 'alert', o.wrong, '待巩固错题', '道')}
      </div>
      <div class="grid grid-2 mt-20">
        <div class="card"><div class="card-head"><h3>快捷操作</h3></div><div class="card-pad">
          <div class="grid grid-2" style="gap:12px">
            <button class="btn btn-ghost" data-page="questions" style="justify-content:flex-start">${icon('plus', 16)} 新增题目</button>
            <button class="btn btn-ghost" data-page="examPapers" style="justify-content:flex-start">${icon('layers', 16)} 创建试卷</button>
            <button class="btn btn-ghost" data-page="analytics" style="justify-content:flex-start">${icon('chart', 16)} 查看成绩分析</button>
            <button class="btn btn-ghost" data-page="students" style="justify-content:flex-start">${icon('users', 16)} 管理学员</button>
          </div></div></div>
        <div class="card"><div class="card-head"><h3>最近考试动态</h3></div><div class="card-pad">
          ${o.recent_exams.map((e) => `<div class="list-item"><span class="mini-icon">${icon('exam', 16)}</span>
            <div style="flex:1;min-width:0"><b style="font-size:13px">${esc(e.student_name)} · ${esc(e.paper_title)}</b>
              <div class="light" style="font-size:11px">${fmtDate(e.submitted_at)}</div></div>
            <b style="color:${e.score >= 60 ? '#0f172a' : '#ef4444'}">${e.score} 分</b></div>`).join('') || '<div class="empty">暂无考试记录</div>'}
        </div></div></div>`;
    bindPageLinks();
  }

  async function renderQuestions() {
    const [courses, r] = await Promise.all([api('/api/courses'), api('/api/admin/questions?' + new URLSearchParams({
      course_id: S.filter.course, type: S.filter.type, keyword: S.filter.keyword,
    }))]);
    const categories = courses.items;
    S.adminQs = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">题库管理</div>
        <div class="page-desc">共 ${r.items.length} 道题目 · 支持单选、多选、判断题的增删改查</div></div>
        <button class="btn btn-primary" id="addQBtn">${icon('plus', 16)} 新增题目</button></div>
      <div class="card card-pad"><div class="flex" style="flex-wrap:wrap">
        <select class="select" id="fCourse" style="width:170px"><option value="">全部课程</option>
          ${categories.map((c) => `<option value="${c.id}" ${String(c.id) === S.filter.course ? 'selected' : ''}>${esc(c.title)}</option>`).join('')}</select>
        <select class="select" id="fType" style="width:140px"><option value="">全部题型</option>
          <option value="single" ${S.filter.type === 'single' ? 'selected' : ''}>单选题</option>
          <option value="multiple" ${S.filter.type === 'multiple' ? 'selected' : ''}>多选题</option>
          <option value="judge" ${S.filter.type === 'judge' ? 'selected' : ''}>判断题</option></select>
        <input class="input" id="fKeyword" placeholder="搜索题干或知识点" style="width:230px" value="${esc(S.filter.keyword)}">
        <button class="btn btn-primary" id="filterQ">查询</button>
        <button class="btn btn-ghost" id="resetQ">重置</button>
      </div></div>
      <div class="card table-wrap mt-16"><table><thead><tr><th>ID</th><th>课程</th><th>题型</th><th>题干</th><th>知识点</th><th>难度</th><th>操作</th></tr></thead>
        <tbody>${r.items.map((q) => `<tr class="q-row"><td class="light">#${q.id}</td><td>${esc(q.course_title)}</td>
          <td>${typeTag(q.type)}</td><td class="table-title" title="${esc(q.stem)}">${esc(q.stem)}</td>
          <td><span class="tag">${esc(q.knowledge)}</span></td><td>${diffTag(q.difficulty)}</td>
          <td><div class="flex"><button class="btn btn-ghost btn-sm" data-action="editQ" data-id="${q.id}">编辑</button>
            <button class="btn btn-danger btn-sm" data-action="delQ" data-id="${q.id}">删除</button></div></td></tr>`).join('')}
        </tbody></table>${r.items.length ? '' : '<div class="empty">没有符合条件的题目</div>'}</div>`;
    $('#filterQ').onclick = () => {
      S.filter.course = $('#fCourse').value; S.filter.type = $('#fType').value; S.filter.keyword = $('#fKeyword').value.trim();
      renderQuestions();
    };
    $('#resetQ').onclick = () => { S.filter = { course: '', type: '', keyword: '' }; renderQuestions(); };
    $('#addQBtn').onclick = () => openQuestionForm(categories, null);
    $$('[data-action="editQ"]').forEach((b) => {
      b.onclick = () => openQuestionForm(categories, S.adminQs.find((q) => q.id === +b.dataset.id));
    });
    $$('[data-action="delQ"]').forEach((b) => {
      b.onclick = () => confirmDelete('删除题目', `确定删除第 ${b.dataset.id} 题吗？引用该题的试卷会自动更新。`, async () => {
        await api('/api/admin/questions/' + b.dataset.id, { method: 'DELETE' });
        toast('题目已删除'); renderQuestions();
      });
    });
  }
  function openQuestionForm(courses, q) {
    const isEdit = !!q;
    const defaults = q || { course_id: courses[0]?.id || 1, type: 'single', stem: '', options: [], answer: [], analysis: '', difficulty: 'medium', knowledge: '' };
    openModal(isEdit ? '编辑题目 #' + q.id : '新增题目', `
      <div class="form-grid">
        <div><label class="field-label">所属课程</label><select class="select" id="qCourse">${courses.map((c) => `
          <option value="${c.id}" ${c.id === defaults.course_id ? 'selected' : ''}>${esc(c.title)}</option>`).join('')}</select></div>
        <div><label class="field-label">题型</label><select class="select" id="qType">
          <option value="single" ${defaults.type === 'single' ? 'selected' : ''}>单选题</option>
          <option value="multiple" ${defaults.type === 'multiple' ? 'selected' : ''}>多选题</option>
          <option value="judge" ${defaults.type === 'judge' ? 'selected' : ''}>判断题</option></select></div>
        <div class="form-full"><label class="field-label">题干</label><textarea class="textarea" id="qStem" placeholder="请输入题目内容">${esc(defaults.stem)}</textarea></div>
        <div class="form-full"><label class="field-label">选项（每行一个，判断题无需填写）</label>
          <textarea class="textarea" id="qOptions" placeholder="选项A&#10;选项B&#10;选项C&#10;选项D">${esc(defaults.options.map((o) => o.text).join('\n'))}</textarea></div>
        <div><label class="field-label">正确答案（如 A 或 A,C；判断题填 T/F）</label><input class="input" id="qAnswer" value="${esc(defaults.answer.join(','))}" placeholder="A 或 A,C"></div>
        <div><label class="field-label">难度</label><select class="select" id="qDifficulty">
          <option value="easy" ${defaults.difficulty === 'easy' ? 'selected' : ''}>简单</option>
          <option value="medium" ${defaults.difficulty === 'medium' ? 'selected' : ''}>中等</option>
          <option value="hard" ${defaults.difficulty === 'hard' ? 'selected' : ''}>困难</option></select></div>
        <div class="form-full"><label class="field-label">知识点标签</label><input class="input" id="qKnowledge" value="${esc(defaults.knowledge)}" placeholder="例如：函数与模块"></div>
        <div class="form-full"><label class="field-label">答案解析</label><textarea class="textarea" id="qAnalysis" placeholder="请输入答案解析">${esc(defaults.analysis)}</textarea></div>
      </div>`,
      `<button class="btn btn-ghost" data-action="closeModal">取消</button><button class="btn btn-primary" id="saveQ">保存题目</button>`);
    $('#saveQ').onclick = async () => {
      const payload = {
        course_id: +$('#qCourse').value, type: $('#qType').value, stem: $('#qStem').value.trim(),
        options: $('#qOptions').value, answer: $('#qAnswer').value.trim(), analysis: $('#qAnalysis').value.trim(),
        difficulty: $('#qDifficulty').value, knowledge: $('#qKnowledge').value.trim(),
      };
      if (!payload.stem || !payload.answer) return toast('题干和答案为必填项', true);
      try {
        await api(isEdit ? '/api/admin/questions/' + q.id : '/api/admin/questions', {
          method: isEdit ? 'PUT' : 'POST', body: payload,
        });
        closeModal(); toast(isEdit ? '题目已更新' : '题目已创建'); renderQuestions();
      } catch (e) { toast(e.message, true); }
    };
  }
  function confirmDelete(title, msg, onOk) {
    openModal(title, `<p style="line-height:1.8">${esc(msg)}</p>`,
      `<button class="btn btn-ghost" data-action="closeModal">取消</button><button class="btn btn-danger" id="confirmDelete">确认删除</button>`);
    $('#confirmDelete').onclick = () => { closeModal(); onOk(); };
  }

  async function renderPapers() {
    const [r, bank, courses] = await Promise.all([
      api('/api/admin/papers'), api('/api/admin/question-bank'), api('/api/courses'),
    ]);
    S.paperList = r.items; S.questionBank = bank.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">组卷管理</div>
        <div class="page-desc">共 ${r.items.length} 套试卷 · 手动选题组卷，控制发布状态</div></div>
        <button class="btn btn-primary" id="addPaperBtn">${icon('plus', 16)} 新建试卷</button></div>
      <div class="card table-wrap"><table><thead><tr><th>ID</th><th>试卷名称</th><th>所属课程</th><th>题目数</th><th>时长</th><th>及格分</th><th>状态</th><th>操作</th></tr></thead>
        <tbody>${r.items.map((p) => `<tr><td class="light">#${p.id}</td><td class="table-title"><b>${esc(p.title)}</b>
          <div class="light" style="font-weight:400;font-size:11px">${esc(p.description)}</div></td>
          <td>${esc(p.course_title)}</td><td>${p.question_count} 题 / ${p.total_score} 分</td><td>${p.duration_min} 分钟</td>
          <td>${p.pass_score} 分</td><td><span class="tag ${p.status === 'published' ? 'green' : ''}">${p.status === 'published' ? '已发布' : '已下线'}</span></td>
          <td><div class="flex"><button class="btn btn-ghost btn-sm" data-action="togglePaper" data-id="${p.id}">${p.status === 'published' ? '下线' : '发布'}</button>
            <button class="btn btn-ghost btn-sm" data-action="editPaper" data-id="${p.id}">编辑</button>
            <button class="btn btn-danger btn-sm" data-action="delPaper" data-id="${p.id}">删除</button></div></td></tr>`).join('')}
        </tbody></table></div>`;
    $('#addPaperBtn').onclick = () => openPaperForm(courses.items, null);
    $$('[data-action="editPaper"]').forEach((b) => {
      b.onclick = () => openPaperForm(courses.items, S.paperList.find((p) => p.id === +b.dataset.id));
    });
    $$('[data-action="togglePaper"]').forEach((b) => {
      b.onclick = async () => {
        const p = S.paperList.find((x) => x.id === +b.dataset.id);
        await api('/api/admin/papers/' + p.id, { method: 'PUT', body: { status: p.status === 'published' ? 'offline' : 'published' } });
        toast(p.status === 'published' ? '试卷已下线' : '试卷已发布，学员端可见'); renderPapers();
      };
    });
    $$('[data-action="delPaper"]').forEach((b) => {
      b.onclick = () => confirmDelete('删除试卷', '确定删除该试卷及其相关考试记录吗？此操作不可恢复。', async () => {
        await api('/api/admin/papers/' + b.dataset.id, { method: 'DELETE' });
        toast('试卷已删除'); renderPapers();
      });
    });
  }
  function openPaperForm(courses, p) {
    const isEdit = !!p;
    const d = p || { title: '', course_id: courses[0]?.id || 1, description: '', duration_min: 30, pass_score: 60, question_ids: [] };
    openModal(isEdit ? '编辑试卷 #' + p.id : '新建试卷', `
      <div class="form-grid">
        <div class="form-full"><label class="field-label">试卷名称</label><input class="input" id="pTitle" value="${esc(d.title)}" placeholder="例如：Python 基础能力测评"></div>
        <div><label class="field-label">所属课程</label><select class="select" id="pCourse">${courses.map((c) => `
          <option value="${c.id}" ${c.id === d.course_id ? 'selected' : ''}>${esc(c.title)}</option>`).join('')}</select></div>
        <div><label class="field-label">考试时长（分钟）</label><input class="input" id="pDuration" type="number" min="1" value="${d.duration_min}"></div>
        <div><label class="field-label">及格分数</label><input class="input" id="pPass" type="number" min="1" value="${d.pass_score}"></div>
        <div><label class="field-label">发布状态</label><select class="select" id="pStatus">
          <option value="offline" ${d.status === 'offline' ? 'selected' : ''}>下线（保存草稿）</option>
          <option value="published" ${d.status === 'published' ? 'selected' : ''}>发布（学员可见）</option></select></div>
        <div class="form-full"><label class="field-label">试卷说明</label><input class="input" id="pDesc" value="${esc(d.description)}" placeholder="简要描述测评范围"></div>
        <div class="form-full"><label class="field-label">选择题目（已选 <b id="pickCount">${d.question_ids.length}</b> 题）</label>
          <div class="picker" id="questionPicker">${S.questionBank.map((q) => `<label><input type="checkbox" value="${q.id}" ${d.question_ids.includes(q.id) ? 'checked' : ''}>
            <span>${typeTag(q.type)} #${q.id} ${esc(q.stem.slice(0, 34))}…<br><span class="light">${esc(q.knowledge)}</span></span></label>`).join('')}</div></div>
      </div>`,
      `<button class="btn btn-ghost" data-action="closeModal">取消</button><button class="btn btn-primary" id="saveP">保存试卷</button>`, true);
    $$('#questionPicker input').forEach((el) => {
      el.onchange = () => { $('#pickCount').textContent = $$('#questionPicker input:checked').length; };
    });
    $('#saveP').onclick = async () => {
      const payload = {
        title: $('#pTitle').value.trim(), course_id: +$('#pCourse').value,
        duration_min: +$('#pDuration').value || 30, pass_score: +$('#pPass').value || 60,
        description: $('#pDesc').value.trim(), status: $('#pStatus').value,
        question_ids: $$('#questionPicker input:checked').map((x) => +x.value),
      };
      if (!payload.title || !payload.question_ids.length) return toast('请填写试卷名称并至少选择一道题', true);
      try {
        await api(isEdit ? '/api/admin/papers/' + p.id : '/api/admin/papers', {
          method: isEdit ? 'PUT' : 'POST', body: payload,
        });
        closeModal(); toast(isEdit ? '试卷已更新' : '试卷已创建'); renderPapers();
      } catch (e) { toast(e.message, true); }
    };
  }

  async function renderAnalytics() {
    const a = await api('/api/admin/analytics');
    S.analytics = a;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">成绩分析</div>
        <div class="page-desc">基于 ${a.total_exams} 场已完成考试的统计与知识点掌握度分析</div></div>
        <button class="btn btn-ghost" data-page="questions">返回题库</button></div>
      <div class="grid grid-4">
        ${statCard('blue', 'exam', a.total_exams, '考试总场次', '场')}
        ${statCard('green', 'check', a.pass_rate + '%', '考试通过率', '')}
        ${statCard('purple', 'chart', a.avg_score, '平均得分', '分')}
        ${statCard('amber', 'users', a.passed, '通过人次', '人')}
      </div>
      <div class="grid grid-2 mt-20">
        <div class="card"><div class="card-head"><h3>考试通过率</h3><span class="sub">及格线 60 分</span></div>
          <div class="card-pad" style="display:flex;align-items:center;justify-content:center;gap:26px;flex-wrap:wrap">
            ${ringSvg(a.pass_rate, '#14b8a6', 176)}
            <div><div class="muted" style="font-size:12px">通过 ${a.passed} 场 / 总计 ${a.total_exams} 场</div>
              <div class="stat-value" style="font-size:30px">${a.pass_rate}<small>%</small></div>
              <div class="tag green">整体表现${a.pass_rate >= 60 ? '达标' : '待提升'}</div></div>
          </div></div>
        <div class="card"><div class="card-head"><h3>分数分布直方图</h3><span class="sub">按分数段统计人数</span></div>
          <div class="chart-box">${histogramSvg(a.score_distribution)}</div></div>
      </div>
      <div class="card mt-20"><div class="card-head"><h3>知识点掌握度</h3><span class="sub">全部考试正确率统计</span></div>
        <div class="card-pad"><div class="grid grid-2" style="gap:10px 34px">
          ${a.knowledge_mastery.map((k) => {
            const color = k.mastery >= 80 ? '#14b8a6' : k.mastery >= 60 ? '#0ea5e9' : '#f59e0b';
            return `<div class="bar-row"><span class="bar-label">${esc(k.knowledge)}</span>
              <span class="bar-track"><span class="bar-fill" style="display:block;width:${k.mastery}%;background:${color}"></span></span>
              <span class="bar-value">${k.mastery}%</span></div>`;
          }).join('')}</div>
          <div class="light" style="font-size:11.5px;margin-top:14px">统计口径：所有已交卷试卷中该知识点题目的答对次数 / 出现次数</div>
        </div></div>`;
    bindPageLinks();
  }

  async function renderStudents() {
    const r = await api('/api/admin/students');
    S.students = r.items;
    $('#main').innerHTML = `
      <div class="page-head"><div><div class="page-title">学员管理</div>
        <div class="page-desc">共 ${r.items.length} 位学员 · 查看学习进度与考试表现</div></div></div>
      <div class="card table-wrap"><table><thead><tr><th>学员</th><th>院系年级</th><th>学习章节</th><th>考试次数</th><th>平均分</th><th>操作</th></tr></thead>
        <tbody>${r.items.map((s) => `<tr><td><div class="flex"><span class="user-avatar" style="width:30px;height:30px">${esc(s.name.slice(0,1))}</span>
          <div><b>${esc(s.name)}</b><div class="light" style="font-size:11px">@${esc(s.username)}</div></div></div></td>
          <td class="muted">${esc(s.grade)}</td><td>${s.chapters_done} 章</td><td>${s.exam_count} 场</td>
          <td><b style="color:${s.avg_score >= 60 ? '#0f172a' : '#ef4444'}">${s.avg_score}</b> 分</td>
          <td><button class="btn btn-ghost btn-sm" data-action="studentDetail" data-id="${s.id}">查看进度</button></td></tr>`).join('')}
        </tbody></table></div>`;
    $$('[data-action="studentDetail"]').forEach((b) => {
      b.onclick = () => {
        const s = S.students.find((x) => x.id === +b.dataset.id);
        openModal(`${s.name} · 学习进度`, `<p class="muted" style="font-size:12px">${esc(s.grade)} · 累计完成 ${s.chapters_done} 个章节，参加 ${s.exam_count} 场考试，平均分 ${s.avg_score}</p>
          <div class="mt-16">${s.courses.length ? s.courses.map((c) => `<div class="bar-row"><span class="bar-label">${esc(c.title)}</span>
            <span class="bar-track"><span class="bar-fill" style="display:block;width:${c.percent}%;background:${esc(c.color)}"></span></span>
            <span class="bar-value">${c.done}/${c.total}</span></div>`).join('') : '<div class="empty">暂无学习进度</div>'}</div>`,
          '<button class="btn btn-ghost" data-action="closeModal">关闭</button>');
      };
    });
  }

  // ---------------- 弹窗 ----------------
  function openModal(title, body, foot, wide) {
    $('#modalRoot').innerHTML = `<div class="modal-mask"><div class="modal ${wide ? 'wide' : ''}">
      <div class="modal-head"><h3>${esc(title)}</h3><button class="close-x" data-action="closeModal">×</button></div>
      <div class="modal-body">${body}</div><div class="modal-foot">${foot || ''}</div></div></div>`;
    $('.modal-mask').onclick = (e) => { if (e.target.classList.contains('modal-mask')) closeModal(); };
    $$('[data-action="closeModal"]').forEach((b) => { b.onclick = closeModal; });
  }
  function closeModal() { $('#modalRoot').innerHTML = ''; }

  // ---------------- 启动 ----------------
  async function boot() {
    bindLogin();
    $$('#modeSwitch button').forEach((b) => {
      b.onclick = () => {
        if (!S.user) return;
        switchMode(b.dataset.mode);
      };
    });
    $('#logoutBtn').onclick = () => logout();
    if (S.token && S.user) {
      try {
        await api('/api/courses');
        $('#loginView').classList.add('hidden');
        $('#appView').classList.remove('hidden');
        if (S.mode === 'admin' && S.user.role !== 'admin') S.mode = 'student';
        if (S.page === 'taking') S.page = S.user.role === 'admin' ? 'dashboard' : 'home';
        await enterPage();
      } catch (_) { logout(true); }
    } else showLogin();
  }
  boot();
})();
