const main = document.querySelector('main');
let config, run, position = 0, busy = false, chosen = '';
const drafts = new Map();
const $ = selector => main.querySelector(selector);
function node(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  if (cls?.includes('answer-text')) element.dir = 'auto';
  return element;
}
function notice(text) { document.querySelector('#notice').textContent = text; }
function fail(text) {
  const error = $('#error');
  if (!error) { notice(text); return; }
  error.textContent = text; error.tabIndex = -1; error.focus();
}
async function api(path, data) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);
  try {
    const response = await fetch(path, {method: data ? 'POST' : 'GET', credentials: 'same-origin',
      signal: controller.signal, headers: data ? {'Content-Type': 'application/json', 'X-CSRF-Token': config.csrf} : {},
      body: data ? JSON.stringify(data) : undefined});
    if (!response.headers.get('Content-Type')?.includes('application/json'))
      throw Error('This address does not provide Interview Studio. Open the address printed by the application launcher.');
    const result = await response.json();
    if (!response.ok) throw Error(result.error || 'The request failed. Please try again.');
    if (config && result.ai_status) config.ai = result.ai_status;
    return result;
  } catch (error) {
    if (error.name === 'AbortError') throw Error('The request timed out. Reload to recover saved answers before retrying.');
    if (error instanceof TypeError) throw Error('Cannot reach Interview Studio. Make sure the application is running, then open the address shown in its terminal.');
    throw error;
  } finally { clearTimeout(timeout); }
}
function shell(html) { main.innerHTML = html; notice(''); main.focus({preventScroll: true}); }
function subjectOptions(select) {
  for (const subject of config.subjects) {
    const unavailable = subject.eligible_difficulties && !Object.values(subject.eligible_difficulties).some(n => n > 0);
    const option = node('option', subject.name + (unavailable ? ' — under review' : '')); option.value = subject.name; option.disabled = unavailable; select.append(option);
  }
  if (chosen && [...select.options].some(o => o.value === chosen && !o.disabled)) select.value = chosen;
}
function sourceName(question) {
  return {dataset: 'Library question', dataset_fallback: 'Library question', ai: 'AI generated question', ai_follow_up: 'AI follow-up'}[question.source] || 'Library question';
}
function home() {
  shell(`<section class="hero"><div class="hero-copy"><div class="eyebrow">PREPARE WITH PURPOSE</div><h1>Think clearly.<br>Interview <em>confidently.</em></h1><p>Build technical confidence, one thoughtful answer at a time. Practice with real interview questions or generate a focused question with your configured AI provider.</p><div class="actions"><a class="button" href="#configure">Start an interview <span aria-hidden="true">↗</span></a><a class="text-link" href="#search">Explore the question library</a></div><p class="privacy">No account. No tracking. External AI is always an explicit choice.</p></div><aside class="panel session-guide"><div class="eyebrow">YOUR PRACTICE WORKSPACE</div><h2>A better way to prepare.</h2><ol><li><strong>Choose your focus</strong><p>Select a specialty, question source and difficulty plan.</p></li><li><strong>Explain your thinking</strong><p>Answer one question at a time. Revisit saved answers without resubmitting.</p></li><li><strong>Turn feedback into a plan</strong><p>Review the reasoning, missing concepts and next steps. Unavailable assessments never become invented scores.</p></li></ol></aside></section><div class="stat-row"><div class="stat"><strong id="row-count"></strong><span>questions in the original corpus</span></div><div class="stat"><strong id="subject-count"></strong><span>specialties to explore</span></div><div class="stat"><strong>3</strong><span>difficulty levels, with a balanced plan</span></div></div><section><div class="section-heading"><h2>Find your starting point</h2><a class="text-link" href="#configure">All specialties ↗</a></div><div class="subject-grid"></div></section><div class="how"><strong>Practice, not a hiring verdict.</strong><p>References may be generic or incorrect. AI feedback is educational and should be checked critically.</p></div>`);
  $('#row-count').textContent = config.rows.toLocaleString('en-US');
  $('#subject-count').textContent = config.subjects.length;
  const names = ['Java', 'Python', 'JavaScript', 'SQL & Databases', 'Machine Learning', 'Cybersecurity', 'System Design', 'Data Science'];
  for (const name of names) {
    const subject = config.subjects.find(s => s.name === name); if (!subject) continue;
    const button = node('button', undefined, 'subject-card');
    const available = subject.eligible_difficulties ? Object.values(subject.eligible_difficulties).reduce((a,b) => a+b,0) : subject.count;
    button.disabled = !available;
    button.append(node('span', '</>', 'subject-icon'), node('strong', name), node('p', available ? `${available.toLocaleString('en-US')} practice questions  ↗` : 'Under review'));
    button.onclick = () => { chosen = name; location.hash = 'configure'; }; $('.subject-grid').append(button);
  }
  if (run && !run.finished) { const resume = node('a', 'Resume your interview', 'button secondary'); resume.href = '#room'; $('.actions').append(resume); }
}
function configure() {
  shell(`<div class="page-intro"><div class="eyebrow">MAKE IT YOUR OWN</div><h1>Set up your next interview.</h1><p>Choose a clear focus. We reduce repeated questions and vary topics within your specialty.</p></div><div class="layout"><section class="panel"><h2>Your practice plan</h2><form id="setup"><label class="field" for="subject"><span>Technical specialty</span></label><select id="subject" name="subject" required><option value="" disabled selected>Choose a specialty</option></select><div class="form-row spaced"><label class="field"><span>Difficulty plan</span><select name="difficulty"><option value="Mixed">Balanced: Easy, Medium & Hard</option><option>Easy</option><option>Medium</option><option>Hard</option></select></label><label class="field"><span>Main questions</span><select name="count"><option value="1">1 question</option><option value="3">3 questions</option><option value="5" selected>5 questions</option><option value="10">10 questions</option></select></label></div><label class="field"><span>Question source</span><select name="source"><option value="dataset">Practice library questions</option><option value="ai">AI generated questions</option></select></label><p id="pool-size" class="small" role="status"></p><div class="source-note notice-inline" id="source-note"></div><section class="ai-settings" aria-labelledby="ai-title"><h3 id="ai-title">Optional: explained AI assessment</h3><input type="hidden" name="ai" value="${config.ai.available ? 'on' : 'off'}"><button type="button" id="ai-toggle" class="button secondary" aria-pressed="${config.ai.available}" aria-describedby="ai-status">${config.ai.available ? 'Disable AI assessment' : 'Enable AI assessment'}</button><p id="ai-status" class="small" role="status" aria-live="polite"></p><p class="small">Assessment may add one targeted follow-up per interview. You may skip it. Generation and grading share the server request budget.</p></section><div id="error" class="error" role="alert"></div><button type="submit" class="button start-button">Start interview →</button></form></section><aside class="panel aside"><div class="eyebrow">WHAT TO EXPECT</div><h2>One question.<br>Your own reasoning.</h2><p>The balanced plan mixes available difficulty levels. A fixed level keeps that difficulty while varying topics.</p><p>Library questions are selected locally. If AI generation fails or returns an unsuitable question, an appropriate dataset question is used with a visible fallback notice.</p><hr><p>AI requests send the specialty, question, relevant session context and your submitted answer to the configured provider. They may incur charges. No credential is sent to this browser.</p><p>Answers stay in this server's memory. Restarting the server clears them.</p></aside></div>`);
  subjectOptions($('#subject'));
  const update = () => {
    const specialty = config.subjects.find(s => s.name === $('#subject').value);
    const level = $('select[name=difficulty]').value;
    const levels = specialty?.eligible_difficulties || specialty?.difficulties;
    const available = specialty ? (level === 'Mixed' ? Object.values(levels).reduce((a,b) => a+b,0) : levels[level]) : 0;
    for (const option of $('select[name=count]').options) option.disabled = Number(option.value) > available;
    if (Number($('select[name=count]').value) > available && available) $('select[name=count]').value = [...$('select[name=count]').options].find(o => !o.disabled)?.value || '1';
    $('#setup button[type=submit]').disabled = !specialty || !available;
    $('#pool-size').textContent = specialty ? `${available} eligible questions before near-duplicate screening. Easy: ${levels.Easy}, Medium: ${levels.Medium}, Hard: ${levels.Hard}. Scarce levels may recur between interviews; reduce the count if too few distinct questions remain.` : 'Choose a specialty to see its question pool.';
    const aiSource = $('select[name=source]').value === 'ai';
    const assessed = $('input[name=ai]').value === 'on';
    $('#source-note').textContent = (aiSource ? `${config.ai.provider_name || "AI"} generates each question when needed. ${config.ai.message} Invalid or unavailable generation uses a labelled dataset fallback.` : 'Practice questions are selected from the library. Enable assessment for personalized feedback on your answers.') + (assessed ? ' Explained AI report enabled.' : ' Assessment is off: you can practice, but no analysis or grade will be produced.');
    $('#setup button[type=submit]').textContent = assessed ? 'Start interview with AI report →' : aiSource ? 'Generate questions (no assessment) →' : 'Start practice (no AI report) →';
  };
  $('#subject').onchange = update; $('select[name=difficulty]').onchange = update; $('select[name=source]').onchange = update;
  $('#ai-status').textContent = `${config.ai.message} Remaining request budget: ${config.ai.remaining_requests}.`;
  $('#ai-toggle').onclick = async event => {
    if (busy) return; busy = true; const button = event.currentTarget; button.disabled = true; $('#setup button[type=submit]').disabled = true;
    $('#ai-status').textContent = 'Checking server configuration only; no provider request is being made…';
    try {
      const fresh = await api('/api/bootstrap'); config.csrf = fresh.csrf; config.ai = fresh.ai;
      const input = $('input[name=ai]');
      if (!fresh.ai.available) { input.value = 'off'; button.setAttribute('aria-pressed', 'false'); button.textContent = 'Enable AI assessment'; $('#ai-status').textContent = `AI assessment cannot be enabled: ${fresh.ai.message}`; }
      else { input.value = input.value === 'on' ? 'off' : 'on'; const active = input.value === 'on'; button.setAttribute('aria-pressed', String(active)); button.textContent = active ? 'Disable AI assessment' : 'Enable AI assessment'; $('#ai-status').textContent = active ? `Assessment enabled. ${fresh.ai.message}` : 'Assessment disabled. Answers will be saved without correctness grades.'; }
      update();
    } catch (error) { $('#ai-status').textContent = error.message; }
    finally { busy = false; button.disabled = false; update(); }
  };
  update();
  $('#setup').onsubmit = async event => {
    event.preventDefault(); if (busy) return;
    const form = new FormData(event.target), button = event.submitter;
    busy = true; button.disabled = true; button.textContent = form.get('source') === 'ai' ? 'Waiting for the AI provider to prepare your first question…' : 'Selecting distinct questions…';
    try {
      run = await api('/api/practice', {subject: form.get('subject'), difficulty: form.get('difficulty'), count: Number(form.get('count')), source: form.get('source'), ai: form.get('ai') === 'on'});
      position = 0; drafts.clear(); location.hash = 'room';
    } catch (error) { fail(error.message); }
    finally { busy = false; button.disabled = false; update(); }
  };
}
async function openQuestion(index, button) {
  if (busy) return; busy = true; if (button) { button.disabled = true; button.textContent = 'Preparing question…'; }
  try {
    if (run.questions[index].generation_status === 'awaiting_generation') run = await api('/api/question', {run_id: run.id, index});
    position = index; room();
  } catch (error) { fail(error.message); if (button) { button.disabled = false; button.textContent = 'Retry next question'; } }
  finally { busy = false; }
}
function evaluationView(answer, index) {
  const box = node('section', undefined, 'reference'); box.append(node('h3', 'Explained feedback'));
  const ev = answer.evaluation;
  if (answer.skipped) { box.append(node('p', 'Optional follow-up skipped. No assessment or score.')); return box; }
  if (answer.nlp) box.append(node('p', `${answer.nlp.word_count} words`, 'small'));
  if (!ev) { box.append(node('p', 'This older session has no assessment. Start a new interview.')); return box; }
  box.append(node('p', ev.status === 'evaluated' ? `${ev.score}/100 · Confidence: ${ev.confidence}` : 'Not graded — no numeric correctness score'), node('p', ev.message || 'Low-confidence assessment: human review is required.'));
  if (run.ai && ['error', 'needs_review'].includes(ev.status)) {
    const retry = node('button', 'Retry assessment', 'button secondary'); retry.type = 'button';
    retry.onclick = async () => {
      if (busy) return; busy = true; retry.disabled = true; retry.textContent = 'Retrying saved answer…';
      try { run = await api('/api/retry-assessment', {run_id: run.id, index}); run.finished ? results() : room(); }
      catch (error) { fail(error.message); retry.disabled = false; retry.textContent = 'Retry assessment'; }
      finally { busy = false; }
    };
    box.append(retry, node('p', 'Retrying uses your assessment allowance. A daily limit must reset before assessment can resume.', 'small'));
  }
  if (ev.criteria) for (const [name, criterion] of Object.entries(ev.criteria)) {
    box.append(node('h4', `${name}${ev.status === 'evaluated' ? ` · ${criterion.score}/4` : ''}`), node('p', criterion.reason, 'answer-text'), node('p', `Your words: “${criterion.evidence}”`, 'small'));
  }
  for (const [field, label] of [['strengths', 'What was correct'], ['gaps', 'Incorrect or missing concepts'], ['recommendations', 'Specific learning actions']]) {
    if (ev[field]) { box.append(node('h4', label)); const list = node('ul'); for (const text of ev[field]) list.append(node('li', text)); if (!ev[field].length) list.append(node('li', 'None identified in this assessment. This is not a guarantee of completeness.')); box.append(list); }
  }
  if (ev.study_notice) box.append(node('p', ev.study_notice, 'small'));
  if (ev.improved_answer) box.append(node('h4', 'An improved candidate answer'), node('p', 'AI-generated study draft, not a verified reference. Check its technical claims.', 'small'), node('p', ev.improved_answer, 'answer-text'));
  return box;
}
function referenceView(question, answer) {
  const detail = node('details', undefined, 'reference');
  detail.append(node('summary', answer.reference ? 'Review the unverified dataset reference' : 'Reference availability'), node('p', question.reference_warning || 'References may be generic, repeated or incorrect.', 'small'), node('p', answer.reference || 'No stored reference exists for this generated question.', 'answer-text'));
  return detail;
}
function room() {
  if (!run) { location.hash = 'configure'; return; }
  position = Math.max(0, Math.min(position, run.questions.length - 1));
  const question = run.questions[position], saved = run.answers[position], key = `${run.id}:${position}`;
  if (question.generation_status === 'awaiting_generation') {
    shell('<section class="panel"><h1>Your next question is not prepared yet.</h1><p>Prepare it once before answering. Failed generation falls back to the dataset.</p><button class="button" id="prepare">Generate AI question</button><div class="error" id="error" role="alert"></div></section>');
    $('#prepare').onclick = () => openQuestion(position, $('#prepare')); return;
  }
  shell(`<div class="session-top"><div><div class="eyebrow">INTERVIEW WORKSPACE</div><p id="session-meta"></p></div><a href="#configure" class="text-link">New interview ↗</a></div><div class="progress" role="progressbar" aria-label="Questions completed"><div></div></div><div class="layout"><section class="panel question-panel"><div class="question-tags"><span class="chip" id="question-number"></span><span class="chip" id="question-source"></span><span class="chip" id="question-level"></span></div><p id="source-message" class="small"></p><div id="followup-context"></div><h1 id="question" class="question-text" dir="auto"></h1><form id="answer-form"><label class="field" for="answer"><span>Your answer</span></label><textarea id="answer" name="answer" aria-label="Your answer" dir="auto" maxlength="6000" required placeholder="Name the mechanism, explain why it fits, and discuss the trade-off…"></textarea><div class="answer-meta"><span>Plain text only. Code is never executed.</span><span id="characters"></span></div><div id="error" class="error" role="alert"></div><div class="actions"><button type="submit" class="button">Save answer & review</button></div></form><div id="comparison"></div><div class="actions" id="question-nav" aria-label="Question navigation"></div></section><aside class="panel aside"><div class="eyebrow">THINK IT THROUGH</div><h2>Show the reasoning,<br>not just the answer.</h2><p>Explain the technique, its mechanism, the trade-off, and how you would verify your approach.</p><p id="session-privacy"></p><hr><p id="question-topic"></p><p>Feedback considers your technical understanding, not whether your wording matches the study reference.</p></aside></div>`);
  $('#session-meta').textContent = `${run.subject} · ${run.base_count} main question${run.base_count === 1 ? '' : 's'} · ${run.answers.length}/${run.questions.length} completed`;
  $('#question-number').textContent = `${question.kind === 'follow_up' ? 'OPTIONAL FOLLOW-UP' : 'QUESTION'} ${position + 1} OF ${run.questions.length}`;
  $('#question-source').textContent = sourceName(question); $('#question-level').textContent = question.difficulty;
  $('#source-message').textContent = (question.source_message || 'Selected from the original corpus with repetition and topic checks.') + ' ' + (run.selection_notice || '');
  $('#question').textContent = question.question; $('#question-topic').textContent = `Topic: ${question.topic}`;
  $('#session-privacy').textContent = run.ai ? 'AI assessment is enabled. Submitted answers go to your configured provider and may incur charges.' : 'Assessment is disabled. Your answer is saved locally without a correctness grade.';
  if (question.kind === 'follow_up') $('#followup-context').append(node('p', `You mentioned “${question.evidence}”. This follow-up focuses on ${question.focus}.`, 'notice-inline'));
  const progress = $('.progress'); progress.setAttribute('aria-valuemin', '0'); progress.setAttribute('aria-valuemax', String(run.questions.length)); progress.setAttribute('aria-valuenow', String(run.answers.length)); progress.firstElementChild.style.width = `${100 * run.answers.length / run.questions.length}%`;
  $('#answer').value = saved ? saved.answer : drafts.get(key) || '';
  const updateLength = () => { $('#characters').textContent = `${$('#answer').value.length.toLocaleString('en-US')} / 6,000`; if (!saved) drafts.set(key, $('#answer').value); };
  $('#answer').oninput = updateLength; updateLength();
  if (position > 0) { const previous = node('button', 'Previous question', 'button secondary'); previous.type = 'button'; previous.onclick = () => { position--; room(); }; $('#question-nav').append(previous); }
  if (saved) {
    $('#answer').readOnly = true; $('#answer-form button').remove();
    $('#comparison').append(node('p', saved.skipped ? 'Follow-up skipped.' : 'Answer saved. Reviewing it never resubmits it.', 'notice-inline'), evaluationView(saved, position), referenceView(question, saved));
    const last = position + 1 === run.questions.length;
    const next = node('button', last ? 'Finish interview & view report' : 'Next question →', 'button');
    next.onclick = () => last ? finishRun(next) : openQuestion(position + 1, next); $('#question-nav').append(next);
  } else if (question.kind === 'follow_up') {
    const skip = node('button', 'Skip optional follow-up', 'button secondary'); skip.type = 'button';
    skip.onclick = async () => { if (busy) return; busy = true; skip.disabled = true; try { run = await api('/api/skip', {run_id: run.id, index: position}); room(); } catch (error) { fail(error.message); skip.disabled = false; } finally { busy = false; } };
    $('#question-nav').append(skip);
  }
  $('#answer-form').onsubmit = async event => {
    event.preventDefault(); if (busy || saved) return;
    if (!$('#answer').value.trim()) { fail('Write your answer before submitting.'); return; }
    busy = true; const button = event.submitter; button.disabled = true;
    button.textContent = run.ai ? 'Saving your answer and waiting for AI assessment…' : 'Saving and analyzing your answer…';
    try { run = await api('/api/answer', {run_id: run.id, index: position, answer: $('#answer').value}); drafts.delete(key); room(); }
    catch (error) { fail(error.message); button.disabled = false; button.textContent = 'Save answer & review'; }
    finally { busy = false; }
  };
}
async function finishRun(button) {
  if (busy) return; busy = true; button.disabled = true; button.textContent = 'Building your report…';
  try { run = await api('/api/finish', {run_id: run.id}); location.hash = 'results'; results(); }
  catch (error) { fail(error.message); button.disabled = false; button.textContent = 'Retry finishing interview'; }
  finally { busy = false; }
}
function results() {
  if (!run || run.answers.length !== run.questions.length) { location.hash = run ? 'room' : 'configure'; return; }
  shell(`<div class="page-intro"><div class="completion-mark" aria-hidden="true">✓</div><h1>Your interview review.</h1><p id="summary"></p><p class="notice-inline" id="report-notice"></p></div><div id="review"></div><div class="actions"><a class="button" href="#configure">Start another interview ↗</a><button id="clear" class="button secondary">Clear this session</button></div><div class="error" id="error" role="alert"></div>`);
  const report = run.report;
  if (!report) { $('#summary').textContent = 'Finish the interview to build its report.'; const button = node('button', 'Finish interview & build report', 'button'); button.onclick = () => finishRun(button); $('#review').append(button); }
  else {
    $('#summary').textContent = `${report.answered} answer${report.answered === 1 ? '' : 's'} in ${report.subject} · ${report.skipped || 0} optional follow-up${report.skipped === 1 ? '' : 's'} skipped.`;
    $('#report-notice').textContent = `${report.notice} ${report.ai_requested ? 'Assessment provider configured: ' + report.provider_name + '.' : 'AI assessment was not requested for this session.'}`;
    const overview = node('section', undefined, 'panel'); overview.append(node('h2', 'Your final interview report'), node('p', report.score === null ? 'Not graded — no overall numeric score' : `${report.score}/100 across assessed answers only`), node('p', `Assessment coverage: ${report.coverage}. Report status: ${report.status}.`), node('p', report.method, 'small'));
    const table = node('table', undefined, 'topic-table'), heading = node('tr');
    for (const text of ['Topic', 'Assessed / answered', 'Score']) heading.append(node('th', text)); table.append(heading);
    for (const topic of report.topics) { const row = node('tr'); for (const text of [topic.topic, `${topic.evaluated}/${topic.answered}`, topic.score === null ? 'Not graded' : `${topic.score}/100`]) row.append(node('td', text)); table.append(row); }
    overview.append(table);
    overview.append(node('h3', 'Topics to review'), node('p', (report.review_topics || []).join(', ') || 'No confidently identified review topics are available.'));
    if (report.status !== 'complete') overview.append(node('p', run.ai ? 'Report incomplete: an assessment failed or needs review. Retry affected answers below. No overall grade is available until all answers are assessed.' : 'AI assessment was disabled for this interview. No technical evaluation or grade was requested.', 'error'));
    for (const [field, label] of [['strengths', 'Your strengths'], ['gaps', 'Your weaknesses and missing concepts'], ['recommendations', 'Your focused learning plan']]) {
      overview.append(node('h3', label)); const list = node('ul');
      for (const item of report[field]) list.append(node('li', `Q${item.question_number} · ${item.topic}: ${item.text}`));
      if (!report[field].length) list.append(node('li', report.evaluated ? 'No specific findings were returned for this section. Review the assessed answers critically.' : 'No sufficiently confident AI findings are available. Review the references critically and arrange a human review; no conclusions were fabricated.'));
      overview.append(list);
    }
    $('#review').append(overview);
    run.questions.forEach((question, index) => { const answer = run.answers[index], card = node('article', undefined, 'result-card');
      card.append(node('span', `QUESTION ${index + 1} · ${sourceName(question)} · ${question.difficulty}`, 'eyebrow'), node('h3', question.question), node('h4', 'Your answer'), node('p', answer.skipped ? 'Optional follow-up skipped.' : answer.answer, 'answer-text'), evaluationView(answer, index), referenceView(question, answer)); $('#review').append(card); });
  }
  $('#clear').onclick = async () => { try { await api('/api/reset', {}); run = null; drafts.clear(); location.hash = 'configure'; } catch (error) { fail(error.message); } };
}
function searchPage() {
  shell(`<div class="page-intro"><div class="eyebrow">QUESTION LIBRARY</div><h1>Follow your curiosity.</h1><p>Find questions by meaning. Search relevance is not a correctness grade.</p></div><section class="panel"><form id="search-form" class="library-form"><label class="field"><span>What do you want to practice?</span><input name="query" required minlength="3" maxlength="600" placeholder="e.g. Java memory management"></label><label class="field"><span>Specialty</span><select id="subject" name="subject"></select></label><label class="field"><span>Difficulty</span><select name="difficulty"><option>Easy</option><option>Medium</option><option>Hard</option></select></label><button class="button" type="submit">Search ↗</button></form><p class="small">References are unverified, and some are shared across different questions.</p><div class="error" id="error" role="alert"></div></section><div id="search-results" aria-live="polite"><p class="empty">Enter a topic to explore the real corpus.</p></div>`);
  subjectOptions($('#subject'));
  $('#search-form').onsubmit = async event => {
    event.preventDefault(); if (busy) return; busy = true; const button = event.submitter; button.disabled = true; button.textContent = 'Searching locally…';
    try {
      const result = await api('/api/search', Object.fromEntries(new FormData(event.target))); const area = $('#search-results'); area.replaceChildren();
      if (!result.confident) area.append(node('p', 'No confident match. These are only the nearest available questions.', 'notice-inline'));
      for (const row of result.results) { const card = node('article', undefined, 'result-card'), detail = node('details'); card.append(node('span', `${row.subject} · ${row.difficulty} · relevance ${row.score.toFixed(3)}`, 'chip'), node('h3', row.question)); detail.append(node('summary', 'Read the unverified reference'), node('p', row.answer, 'answer-text')); card.append(detail); area.append(card); }
      if (!result.results.length) area.append(node('p', 'No questions match these filters.', 'empty'));
    } catch (error) { fail(error.message); } finally { busy = false; button.disabled = false; button.textContent = 'Search ↗'; }
  };
}
function route() {
  if (!config) return; const path = location.hash.slice(1) || 'home';
  document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('active', a.dataset.nav === path));
  ({home, configure, room, results, search: searchPage}[path] || home)(); window.scrollTo(0, 0);
}
function startupHelp(message) {
  const box = node('section', undefined, 'panel startup-help'); box.append(node('h1', 'Start Interview Studio'), node('p', message), node('p', 'For interviews with answer analysis, run the launcher in a terminal at the project root. Enter your service key only at its hidden prompt:'));
  box.append(node('pre', 'powershell -NoProfile -ExecutionPolicy Bypass -File ./local_interviewer/start-groq.ps1'), node('p', 'Open the local address printed by the launcher. Keep its terminal open. For practice without analysis, add -DatasetOnly. Complete the one-time setup first if the runtime is missing.'));
  const retry = node('button', 'Check connection again', 'button'); retry.onclick = boot; box.append(retry); main.replaceChildren(box);
}
async function boot() {
  main.replaceChildren(node('div', 'Opening your interview workspace…', 'loading'));
  if (location.protocol === 'file:') { startupHelp('Do not open the HTML file directly. This application needs its local Python server.'); return; }
  try {
    config = await api('/api/bootstrap');
    const testBanner = document.querySelector('#test-environment');
    testBanner.hidden = !config.test_mode;
    testBanner.textContent = config.test_mode ? 'Test environment — scripted feedback, not a real AI assessment.' : '';
    if (config.test_mode) document.querySelector('.local-badge').textContent = 'TEST ONLY · SCRIPTED FEEDBACK';
    if (config.app_id !== 'ai-interviewer-local' || !Array.isArray(config.subjects) || !config.csrf) throw Error('This is not the interview API, or the server needs restarting after an update.');
    run = config.run; position = run ? Math.min(run.answers.length, run.questions.length - 1) : 0; route();
  } catch (error) { startupHelp(error.message); }
}
window.addEventListener('hashchange', route);
window.addEventListener('beforeunload', event => { if ($('#answer')?.value && !$('#answer').readOnly) { event.preventDefault(); event.returnValue = ''; } });
document.querySelector('.skip').onclick = event => { event.preventDefault(); main.focus(); main.scrollIntoView({block: 'start'}); };
boot();
