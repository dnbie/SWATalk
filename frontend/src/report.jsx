import React from 'react';
import { ArrowDownToLine, ChartNoAxesCombined, ClipboardList, Compass, Pencil, Target, Volume2 } from 'lucide-react';

const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2, minimumFractionDigits: 0 });
const number = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });
const fields = { budget: 'Investment budget', startup: 'Initial investment', price: 'Selling price / unit', variable: 'Variable cost / unit', fixed: 'Fixed cost / month', units: 'Sales units / month' };
const metrics = { units: 'Monthly sales', revenue: 'Monthly revenue', variable_total: 'Variable expenses', gross_profit: 'Gross profit', net_profit: 'Operating profit', margin: 'Profit margin', break_even: 'Break-even units', recovery: 'Recovery (months)' };
const cash = new Set(['revenue', 'variable_total', 'gross_profit', 'net_profit']);

function display(key, value) {
  if (value == null) return '—';
  if (cash.has(key)) return currency.format(value);
  return number.format(value) + (key === 'margin' ? '%' : '');
}

export function Report({ state, revise, play, speaking, stop, muted }) {
  const report = state.report;
  if (!report) return <section className="panel empty"><ChartNoAxesCombined size={34}/><h2>Your assessment will appear here</h2><p>Complete the business interview to see your financial outlook and 30-day roadmap.</p></section>;
  const { finance, recommendation } = report;
  const baseline = finance.scenarios[1];
  return <div className="report">
    <section className="panel report-hero">
      <div><div className="eyebrow"><Compass size={15}/> Business assessment</div><h2>{recommendation.label}</h2><p>{recommendation.reason}</p><small>{recommendation.uncertainty}</small></div>
      <div className="report-actions">{report.spoken && <button className="secondary" disabled={muted} onClick={speaking ? stop : play}><Volume2 size={17}/> {speaking ? 'Stop audio' : 'Hear Tamil summary'}</button>}<a className="secondary" href={'/api/assessments/' + state.id + '/report'} download><ArrowDownToLine size={17}/> Download report</a></div>
    </section>
    {baseline && <div className="metric-grid">{['revenue', 'net_profit', 'break_even', 'recovery'].map(key => <div className="panel metric" key={key}><span>{metrics[key]}</span><strong>{display(key, baseline[key])}</strong><small>Realistic scenario</small></div>)}</div>}
    <section className="panel report-section">
      <h3><ChartNoAxesCombined size={20}/> Financial assumptions</h3>
      <p>Choose a field to revise by voice or keyboard. RAAJI recalculates when you submit the new value.</p>
      <div className="assumptions">{Object.entries(fields).map(([key, label]) => <button key={key} onClick={() => revise(key, label)}><span>{label}<strong>{finance.inputs[key] == null ? 'Missing' : (key === 'units' ? number : currency).format(finance.inputs[key])}</strong></span><Pencil size={15}/></button>)}</div>
      {finance.missing.length > 0 && <p role="status">Missing inputs: {finance.missing.map(key => fields[key]).join(', ')}.</p>}
      {baseline && <div className="table-wrap"><table><thead><tr><th>Monthly scenarios</th>{finance.scenarios.map(s => <th key={s.name}>{s.name}</th>)}</tr></thead><tbody>{Object.entries(metrics).map(([key, label]) => <tr key={key}><th scope="row">{label}</th>{finance.scenarios.map(s => <td key={s.name}>{display(key, s[key])}</td>)}</tr>)}</tbody></table><small>— indicates an unavailable or undefined result.</small></div>}
    </section>
    <section className="panel report-section"><h3><Target size={20}/> SWOT analysis</h3><div className="insight-grid">{Object.entries(report.swot).map(([key, value]) => <article key={key}><h4>{key}</h4><p>{value}</p></article>)}</div></section>
    <section className="panel report-section"><h3><Compass size={20}/> Consulting analysis</h3><div className="insight-grid">{report.insights.map(item => <article key={item.title}><h4>{item.title}</h4><p>{item.body}</p></article>)}</div>{report.ai_insights && <><h4>Live AI hypotheses</h4><div className="insight-grid" lang="ta">{report.ai_insights.map((item, i) => <article key={i}><h4>{item.title}</h4><p>{item.body}</p></article>)}</div></>}</section>
    <section className="panel report-section"><h3><ClipboardList size={20}/> 30-day validation roadmap</h3><div className="insight-grid">{report.roadmap.map(item => <article key={item.days}><small>{item.days}</small><h4>{item.title}</h4><p>{item.milestone}</p><p><strong>Resources</strong> · {item.resources}</p></article>)}</div></section>
    <section className="panel report-section"><h3>Evidence & assumptions</h3><small>{state.sample ? 'Sample scenario · ' : ''}{report.source}</small>
      <details open><summary>Verified information</summary><ul>{report.verified.map(value => <li key={value}>{value}</li>)}</ul></details>
      <details><summary>{state.sample ? 'Sample inputs' : 'Founder-provided information'}</summary><dl>{Object.entries(report.facts).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl></details>
      <details open><summary>Analysis assumptions</summary><ul>{report.assumptions.map(value => <li key={value}>{value}</li>)}</ul></details>
    </section>
  </div>;
}
