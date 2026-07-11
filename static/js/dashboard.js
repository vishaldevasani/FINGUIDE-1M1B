function statRow(label, value) {
  return `<div class="stat-row"><span>${label}</span><span>${value}</span></div>`;
}

const SESSION_KEY = 'finguide_session_token';
let sessionToken = localStorage.getItem(SESSION_KEY);
if (!sessionToken) {
  sessionToken = crypto.randomUUID();
  localStorage.setItem(SESSION_KEY, sessionToken);
}

document.getElementById('calcHealthBtn').addEventListener('click', async () => {
  const payload = {
    monthly_income: +document.getElementById('hIncome').value,
    monthly_expenses: +document.getElementById('hExpenses').value,
    total_debt: +document.getElementById('hDebt').value,
    liquid_savings: +document.getElementById('hSavings').value,
  };
  const res = await fetch('/api/dashboard/health-score', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById('healthResult').innerHTML = `
    <div class="risk-badge risk-safe" style="margin-bottom: 10px;">${data.rating} — ${data.overall_score}/100</div>
    ${statRow('Savings score', data.savings_score + '/100')}
    ${statRow('Debt score', data.debt_score + '/100')}
    ${statRow('Emergency fund score', data.emergency_fund_score + '/100')}
    ${statRow('Debt-to-income ratio', data.debt_to_income_ratio)}
    ${statRow('Emergency fund coverage', data.emergency_fund_months_covered + ' months')}
  `;
});

document.getElementById('calcEmiBtn').addEventListener('click', async () => {
  const payload = {
    principal: +document.getElementById('loanPrincipal').value,
    annual_rate_pct: +document.getElementById('loanRate').value,
    tenure_years: +document.getElementById('loanTenure').value,
  };
  const res = await fetch('/api/dashboard/emi-calculator', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById('emiResult').innerHTML = `
    ${statRow('Monthly EMI', '₹' + data.monthly_emi.toLocaleString('en-IN'))}
    ${statRow('Total payment', '₹' + data.total_payment.toLocaleString('en-IN'))}
    ${statRow('Total interest', '₹' + data.total_interest.toLocaleString('en-IN'))}
  `;
});

document.getElementById('checkScamBtn').addEventListener('click', async () => {
  const text = document.getElementById('scamText').value.trim();
  if (!text) return;
  const res = await fetch('/api/scam/analyze', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }),
  });
  const data = await res.json();

  let badgeClass = 'risk-safe';
  if (data.risk_score >= 60) badgeClass = 'risk-high';
  else if (data.risk_score >= 30) badgeClass = 'risk-medium';

  document.getElementById('scamResult').innerHTML = `
    <div class="risk-badge ${badgeClass}" style="margin-bottom: 12px;">${data.verdict} — Risk ${data.risk_score}/100</div>
    <p style="color: var(--muted); font-size: 13px; margin-bottom: 10px;">${data.reasons.join(' · ')}</p>
    <p style="font-size: 13.5px; line-height: 1.6;">${data.recommendation}</p>
  `;
});

document.getElementById('findSchemesBtn').addEventListener('click', async () => {
  const profile = document.getElementById('profileSelect').value;
  const res = await fetch(`/api/schemes/find?profile=${profile}`);
  const data = await res.json();

  document.getElementById('schemeResult').innerHTML = data.schemes.map((s) => `
    <div class="stat-row" style="display:block; padding: 12px 0;">
      <strong style="font-size: 13.5px;">${s.name}</strong>
      <p style="color: var(--muted); font-size: 12.5px; margin: 4px 0 0;">${s.summary}</p>
    </div>
  `).join('');
});

document.getElementById('calcGoalBtn').addEventListener('click', async () => {
  const payload = {
    goal_amount: +document.getElementById('goalAmount').value,
    months_remaining: +document.getElementById('goalMonths').value,
    current_savings: +document.getElementById('goalCurrent').value,
    annual_return_pct: +document.getElementById('goalReturn').value,
  };
  const res = await fetch('/api/tools/savings-goal', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById('goalResult').innerHTML =
    statRow('Required monthly savings', '₹' + data.required_monthly_contribution.toLocaleString('en-IN'));
});

document.getElementById('calcRiskBtn').addEventListener('click', async () => {
  const payload = {
    age_bracket: document.getElementById('riskAge').value,
    horizon_years: +document.getElementById('riskHorizon').value,
    drop_reaction: document.getElementById('riskReaction').value,
  };
  const res = await fetch('/api/tools/investment-risk', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  const data = await res.json();
  const alloc = data.suggested_allocation;
  document.getElementById('riskResult').innerHTML = `
    <div class="risk-badge risk-medium" style="margin-bottom: 10px; text-transform: capitalize;">${data.risk_profile} profile</div>
    ${statRow('Suggested equity', alloc.equity + '%')}
    ${statRow('Suggested debt', alloc.debt + '%')}
    ${statRow('Suggested gold', alloc.gold + '%')}
  `;
});

// Indicative reference rates (relative to INR). For education/demo purposes —
// a production build would call a live FX API.
const FX_RATES_TO_INR = { INR: 1, USD: 83.5, EUR: 90.2, GBP: 105.8, AED: 22.7 };

document.getElementById('convertFxBtn').addEventListener('click', () => {
  const amount = +document.getElementById('fxAmount').value;
  const from = document.getElementById('fxFrom').value;
  const to = document.getElementById('fxTo').value;
  const inInr = amount * FX_RATES_TO_INR[from];
  const converted = inInr / FX_RATES_TO_INR[to];
  document.getElementById('fxResult').innerHTML =
    statRow(`${amount} ${from} =`, converted.toLocaleString('en-IN', { maximumFractionDigits: 2 }) + ' ' + to);
});

document.getElementById('loadQuizBtn').addEventListener('click', async () => {
  const topic = document.getElementById('quizTopic').value;
  const res = await fetch(`/api/quiz/${topic}`);
  const data = await res.json();

  const container = document.getElementById('quizContainer');
  container.innerHTML = data.questions.map((q, i) => `
    <div style="margin-bottom: 16px;">
      <p style="font-size: 13.5px; margin-bottom: 8px;">${i + 1}. ${q.question}</p>
      ${q.options.map((opt, idx) => `
        <label style="display:block; font-size:13px; color:var(--muted); margin-bottom:4px; cursor:pointer;">
          <input type="radio" name="${q.id}" value="${idx}"> ${opt}
        </label>
      `).join('')}
    </div>
  `).join('') + '<button class="btn btn-primary" id="submitQuizBtn">Submit answers</button><div id="quizScoreResult" style="margin-top:14px;"></div>';

  document.getElementById('submitQuizBtn').addEventListener('click', async () => {
    const answers = {};
    data.questions.forEach((q) => {
      const selected = document.querySelector(`input[name="${q.id}"]:checked`);
      if (selected) answers[q.id] = +selected.value;
    });

    const submitRes = await fetch(`/api/quiz/${topic}/submit`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_token: sessionToken, answers }),
    });
    const result = await submitRes.json();
    document.getElementById('quizScoreResult').innerHTML =
      `<div class="risk-badge risk-safe">Score: ${result.score} / ${result.total}</div>`;
  });
});

document.getElementById('addExpenseBtn').addEventListener('click', async () => {
  const category = document.getElementById('expCategory').value.trim();
  const amount = +document.getElementById('expAmount').value;
  if (!category || !amount) return;

  await fetch('/api/tools/expenses', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_token: sessionToken, category, amount }),
  });

  const res = await fetch(`/api/tools/expenses/${sessionToken}`);
  const data = await res.json();

  document.getElementById('expenseResult').innerHTML = `
    ${statRow('Total spent', '₹' + data.total.toLocaleString('en-IN'))}
    ${Object.entries(data.by_category).map(([cat, amt]) => statRow(cat, '₹' + amt.toLocaleString('en-IN'))).join('')}
  `;
  document.getElementById('expCategory').value = '';
  document.getElementById('expAmount').value = '';
});
