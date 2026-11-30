from html import escape
import os
from typing import Annotated, Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, StringConstraints

from . import storage
from .analysis import enrich, report
from .interview import GREETING, LABELS, QUESTIONS, next_key, turn

app = FastAPI(title='RAAJI AI', version='1.0.0')

SAMPLES = {
    'snacks': ('Millet snack boxes', ['Coimbatore', '75000', 'Home cooking and weekly catering', 'Office commuters', 'Local bakeries and tea shops', 'Home kitchen and existing oven', '45000', '120', '55', '8500', '240', 'Build 30 repeat customers', 'Low risk, cap pilot spending']),
    'tailoring': ('Tailoring and alterations', ['Madurai', '50000', 'Three years of tailoring', 'Students and nearby households', 'Two alteration shops reported by founder', 'Sewing machine at home', '18000', '250', '60', '4500', '110', 'Cover monthly overhead in month one', 'Moderate risk']),
}


class Start(BaseModel):
    sample: Literal['snacks', 'tailoring'] | None = None


class Reply(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]
    confidence: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    revision: bool = False
    field: Literal['budget', 'startup', 'price', 'variable', 'fixed', 'units'] | None = None
    version: int = Field(ge=0)
    request_id: UUID | None = None


def state_view(state):
    key = next_key(state)
    public = {key: value for key, value in state.items() if key != 'last_request_id'}
    return {**public, 'step': len(state['answers']), 'total': len(QUESTIONS),
            'active_field': key, 'active_label': LABELS.get(key), 'complete': key is None}


def find(id):
    state = storage.get(id)
    if state is None:
        raise HTTPException(404, 'Assessment not found')
    return state


@app.get('/api/health')
def health():
    keys = ('LLM_BASE_URL', 'LLM_API_KEY', 'LLM_MODEL')
    return {'status': 'ok', 'mode': 'live' if os.getenv('RAAJI_MODE') == 'live' and all(os.getenv(k) for k in keys) else 'demo'}


@app.get('/api/assessments')
def history():
    return [dict(id=s['id'], idea=s['answers'].get('idea', 'Untitled idea'), updated=s['updated'],
                 complete=next_key(s) is None, sample=s.get('sample')) for s in storage.all_assessments()]


@app.post('/api/assessments', status_code=201)
def create(body: Start):
    state = {'messages': [{'role': 'assistant', 'text': GREETING}], 'answers': {}, 'numbers': {}, 'pending': {},
             'report': None, 'sample': body.sample}
    if body.sample:
        idea, values = SAMPLES[body.sample]
        for value in (idea, *values):
            state['messages'].append({'role': 'assistant', 'text': turn(state, value, None)})
        state['report'] = report(state)
    return state_view(storage.create(state))


@app.get('/api/assessments/{id}')
def read(id: UUID):
    return state_view(find(id))


@app.post('/api/assessments/{id}/turn')
def reply(id: UUID, body: Reply):
    state = find(id)
    request_id = str(body.request_id) if body.request_id is not None else None
    if request_id is not None and state.get('last_request_id') == request_id:
        return state_view(state)
    if state['version'] != body.version:
        raise HTTPException(409, 'Assessment changed. Reload the latest version.')
    previous = state['answers'].copy()
    message = turn(state, body.text, body.confidence, body.revision, body.field)
    state['messages'].append({'role': 'assistant', 'text': message})
    if next_key(state) is None and (state['report'] is None or previous != state['answers']):
        analysis = report(state)
        if not state['sample']:
            if state['report'] is None:
                analysis = enrich(analysis)
            elif state['report'].get('ai_insights'):
                analysis['ai_insights'] = state['report']['ai_insights']
                analysis['source'] = 'Live AI hypotheses from the original interview + updated calculations'
        state['report'] = analysis
    state['last_request_id'] = request_id
    if not storage.save(state):
        latest = find(id)
        if request_id is not None and latest.get('last_request_id') == request_id:
            return state_view(latest)
        raise HTTPException(409, 'Assessment changed. Reload the latest version.')
    return state_view(state)


@app.get('/api/assessments/{id}/report', response_class=HTMLResponse)
def download(id: UUID):
    state = find(id)
    assessment = state['report']
    if not assessment:
        raise HTTPException(409, 'Complete the interview first')
    def section(title, values):
        return f'<h2>{escape(title)}</h2><ul>' + ''.join(f'<li>{escape(str(x))}</li>' for x in values) + '</ul>'
    recommendation = assessment['recommendation']
    financial_labels = {'units':'Monthly units', 'revenue':'Revenue (INR)', 'variable_total':'Variable costs (INR)',
                        'gross_profit':'Gross profit (INR)', 'net_profit':'Operating profit (INR)', 'margin':'Margin (%)',
                        'break_even':'Break-even (units/month)', 'recovery':'Recovery (months)'}
    finance = assessment['finance']
    metrics = [f'{LABELS[k]}: {v:g}' for k, v in finance['inputs'].items()]
    metrics += [f'Missing: {LABELS[k]}' for k in finance['missing']]
    html = '<!doctype html><html lang="en"><meta charset="utf-8"><title>RAAJI assessment</title><body>'
    html += '<h1>RAAJI AI · Business assessment</h1><p>Validate Before You Invest</p>'
    html += section('Assessment source', [assessment['source'], 'Sample scenario' if state['sample'] else 'Founder interview'])
    html += section(recommendation['label'], [recommendation['reason'], recommendation['uncertainty']])
    html += section('Financial inputs', metrics)
    for scenario in finance['scenarios']:
        html += section(scenario['name'], [f"{label}: {scenario[key] if scenario[key] is not None else 'Unavailable'}" for key, label in financial_labels.items()])
    html += section('SWOT', [f'{k}: {v}' for k, v in assessment['swot'].items()])
    html += section('Consulting analysis', [f"{x['title']}: {x['body']}" for x in assessment['insights']])
    if assessment.get('ai_insights'):
        html += section('Live AI hypotheses', [f"{x['title']}: {x['body']}" for x in assessment['ai_insights']])
    html += section('30-day validation plan', [f"{x['days']} · {x['title']} — {x['milestone']} ({x['resources']})" for x in assessment['roadmap']])
    html += section('Verified information', assessment['verified'])
    html += section('Founder-provided information', [f'{k}: {v}' for k, v in assessment['facts'].items()])
    html += section('Assumptions', assessment['assumptions']) + '</body></html>'
    return HTMLResponse(html, headers={'Content-Disposition': 'attachment; filename="raaji-assessment.html"'})
