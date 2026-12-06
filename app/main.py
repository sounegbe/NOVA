"""Public inspection API and lightweight browser interface for NOVA."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, field_validator

from research.experiment_engine import Experiment, ExperimentEngine
from research.capabilities import assess_capability, list_capabilities
from research.web_research import research_question

app = FastAPI(
    title="NOVA Research Laboratory",
    description="Run small, transparent experiments through NOVA's nine-stage research cycle.",
    version="0.2.0",
)

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101827"><title>NOVA — Research Laboratory</title>
<style>
:root{color-scheme:dark;--bg:#0b1120;--panel:#121c2e;--line:#26364e;--muted:#9aabc2;--text:#edf4ff;--accent:#72e0c1;--blue:#83aaff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 15% 0,#1a3150 0,transparent 36%),var(--bg);color:var(--text);font:15px/1.55 Inter,ui-sans-serif,system-ui,sans-serif}
main{width:min(1060px,92vw);margin:48px auto 80px}.eyebrow{color:var(--accent);font-size:12px;font-weight:800;letter-spacing:.18em;text-transform:uppercase}h1{font-size:clamp(36px,6vw,62px);line-height:1.04;margin:12px 0}h1 span{color:var(--accent)}.intro{color:var(--muted);max-width:690px;font-size:17px}.panel{background:linear-gradient(145deg,#17243a,#101a2b);border:1px solid var(--line);border-radius:18px;padding:24px;margin-top:24px;box-shadow:0 18px 60px #0003}.cycle{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}.cycle span{border:1px solid var(--line);background:#0c1626;padding:7px 10px;border-radius:99px;font-size:12px;color:#c5d4e8}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.field{display:flex;flex-direction:column;gap:7px}.field label{font-size:13px;color:#b7c7db}.field input,.field select{width:100%;padding:12px 13px;border:1px solid var(--line);border-radius:10px;background:#0a1424;color:var(--text);font:inherit}.field input:focus,.field select:focus{outline:2px solid var(--blue);outline-offset:1px}.wide{grid-column:1/-1}button{margin-top:18px;background:var(--accent);color:#09201c;border:0;border-radius:10px;padding:12px 18px;font-weight:800;font-size:14px;cursor:pointer}button:disabled{opacity:.6;cursor:wait}.muted{color:var(--muted)}.result{display:none}.status{display:inline-block;border-radius:99px;padding:5px 10px;background:#123e37;color:var(--accent);font-size:12px;font-weight:800}.status.fail{background:#48252b;color:#ffb2b8}.stages{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin:18px 0}.stage{padding:11px;border:1px solid var(--line);border-radius:10px;background:#0c1626;font-size:12px}.stage.done{border-color:#286b5e;color:var(--accent)}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#091321;border:1px solid var(--line);border-radius:10px;padding:14px;color:#c6d8ef}.foot{margin-top:28px;color:var(--muted);font-size:12px}@media(max-width:650px){main{margin-top:30px}.grid{grid-template-columns:1fr}.wide{grid-column:auto}.stages{grid-template-columns:repeat(2,minmax(0,1fr))}.panel{padding:18px}}
</style></head><body><main>
<div class="eyebrow">Experimental reasoning environment</div><h1>NOVA <span>Research Lab</span></h1>
<p class="intro">Turn a question into a testable experiment. Run a controlled action, inspect the observation, compare it with your prediction, and see exactly what NOVA records.</p>
<div class="cycle" aria-label="Nine-stage research cycle"><span>01 Question</span><span>02 Hypothesis</span><span>03 Prediction</span><span>04 Design</span><span>05 Action</span><span>06 Observation</span><span>07 Comparison</span><span>08 Conclusion</span><span>09 Model update</span></div>
<section class="panel"><h2>Capability check</h2><p class="muted">Check what this NOVA version can actually do before requesting a task.</p><div class="grid"><div class="field"><label for="capability">Requested capability</label><input id="capability" value="web research" maxlength="100"></div><div class="field" style="justify-content:end"><button id="check-capability" type="button">Check capability</button></div></div><pre id="capability-result" aria-live="polite">Choose a capability and check it.</pre></section>
<section class="panel"><h2>Research a question</h2><p class="muted">NOVA searches Wikipedia and Crossref. Review original sources; results are evidence leads, not verified conclusions.</p><div class="field"><label for="research-question">Question to investigate</label><input id="research-question" maxlength="240" value="What languages are spoken in Benue State, Nigeria?"></div><button id="research-button" type="button">Search reference sources</button><span id="research-message" class="muted" role="status" style="margin-left:12px"></span><pre id="research-result" aria-live="polite">Your source-attributed report will appear here.</pre></section>
<section class="panel"><h2>Run a sample experiment</h2><p class="muted">This public demo performs simple arithmetic only. It does not execute code supplied by visitors or call an external AI model.</p>
<form id="experiment"><div class="grid">
<div class="field wide"><label for="question">Research question</label><input id="question" maxlength="240" value="Does the selected operation produce the expected result?" required></div>
<div class="field"><label for="left">First number</label><input id="left" type="number" step="any" value="12" required></div>
<div class="field"><label for="right">Second number</label><input id="right" type="number" step="any" value="3" required></div>
<div class="field"><label for="operation">Operation</label><select id="operation"><option value="add">Addition (+)</option><option value="subtract">Subtraction (−)</option><option value="multiply">Multiplication (×)</option><option value="divide">Division (÷)</option></select></div>
<div class="field"><label for="expected">Expected result</label><input id="expected" type="number" step="any" value="15" required></div>
</div><button id="run" type="submit">Run experiment</button><span id="message" class="muted" role="status" style="margin-left:12px"></span></form></section>
<section class="panel result" id="result" aria-live="polite"><div class="eyebrow">Experiment report</div><h2 id="result-title">Result</h2><span id="status" class="status">Completed</span><div class="stages" id="stages"></div><div class="grid"><div><h3>Observation</h3><pre id="observation"></pre></div><div><h3>Comparison</h3><pre id="comparison"></pre></div><div class="wide"><h3>Conclusion</h3><pre id="conclusion"></pre></div><div class="wide"><h3>Model update</h3><pre id="model"></pre></div></div></section>
<p class="foot">NOVA v0.2.0 · Research results are returned per request and are not yet saved as persistent knowledge. This demo is a reconstructed foundation, not the recovered historical NOVA source.</p>
</main><script>
const capabilityButton=document.querySelector('#check-capability');
capabilityButton.addEventListener('click',async()=>{capabilityButton.disabled=true;const output=document.querySelector('#capability-result');output.textContent='Checking…';try{const response=await fetch('/api/capabilities/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({requested:document.querySelector('#capability').value})});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Capability check failed');output.textContent=JSON.stringify(data,null,2);}catch(error){output.textContent=error.message;}finally{capabilityButton.disabled=false;}});
const researchButton=document.querySelector('#research-button');
researchButton.addEventListener('click',async()=>{researchButton.disabled=true;const output=document.querySelector('#research-result'),msg=document.querySelector('#research-message');output.textContent='Searching configured sources…';msg.textContent='';try{const response=await fetch('/api/research',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:document.querySelector('#research-question').value,max_results:5})});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Research request failed');output.textContent=JSON.stringify(data,null,2);msg.textContent='Research status: '+data.status;}catch(error){msg.textContent=error.message;}finally{researchButton.disabled=false;}});
const form=document.querySelector('#experiment'),button=document.querySelector('#run'),message=document.querySelector('#message');
form.addEventListener('submit',async e=>{e.preventDefault();button.disabled=true;message.textContent='Running experiment…';
const payload={question:document.querySelector('#question').value,left:Number(document.querySelector('#left').value),right:Number(document.querySelector('#right').value),operation:document.querySelector('#operation').value,expected:Number(document.querySelector('#expected').value)};
try{const response=await fetch('/api/experiments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok)throw new Error(data.detail||'Experiment failed');
document.querySelector('#result').style.display='block';document.querySelector('#result-title').textContent=data.question;document.querySelector('#status').textContent=data.status;document.querySelector('#status').className='status'+(data.status==='failed'?' fail':'');
document.querySelector('#stages').innerHTML=data.stages_completed.map((s,i)=>'<div class="stage done">✓ '+String(i+1).padStart(2,'0')+' · '+s+'</div>').join('');
document.querySelector('#observation').textContent=JSON.stringify(data.observation,null,2);document.querySelector('#comparison').textContent=JSON.stringify(data.comparison,null,2);document.querySelector('#conclusion').textContent=data.conclusion||'No conclusion: action failed.';document.querySelector('#model').textContent=JSON.stringify(data.model_update,null,2);message.textContent='Experiment complete.';
}catch(error){message.textContent=error.message}finally{button.disabled=false;}});
</script></body></html>"""


class ExperimentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=240)
    left: float = Field(allow_inf_nan=False)
    right: float = Field(allow_inf_nan=False)
    operation: Literal["add", "subtract", "multiply", "divide"]
    expected: float = Field(allow_inf_nan=False)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value.strip()


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    return HTMLResponse(PAGE)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "NOVA Research Laboratory", "version": "0.2.0"}


@app.get("/api/capabilities")
def capabilities() -> dict:
    return {"capabilities": list_capabilities()}


class CapabilityRequest(BaseModel):
    requested: str = Field(min_length=1, max_length=100)

    @field_validator("requested")
    @classmethod
    def validate_requested(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("requested capability must not be blank")
        return value


@app.post("/api/capabilities/assess")
def capability_assessment(request: CapabilityRequest) -> dict:
    return assess_capability(request.requested)


@app.post("/api/experiments")
def run_experiment(request: ExperimentRequest) -> dict:
    if request.operation == "divide" and request.right == 0:
        raise HTTPException(status_code=422, detail="Division by zero is not allowed.")

    operations = {
        "add": lambda: request.left + request.right,
        "subtract": lambda: request.left - request.right,
        "multiply": lambda: request.left * request.right,
        "divide": lambda: request.left / request.right,
    }
    action = operations[request.operation]
    engine = ExperimentEngine()
    experiment = Experiment(
        question=request.question.strip(),
        hypothesis=f"The {request.operation} operation applies to the two supplied numbers.",
        prediction=f"The expected result is {request.expected}.",
        design=f"Apply {request.operation} to {request.left} and {request.right}.",
        expected_result=request.expected,
    )
    result = engine.run(experiment, action)
    record = engine.model.get(experiment.question)
    return {
        "status": result.status,
        "question": experiment.question,
        "stages_completed": list(result.stages_completed),
        "observation": result.observed_result,
        "comparison": {
            "expected": request.expected,
            "matched_prediction": result.matched_prediction,
        },
        "conclusion": result.conclusion,
        "error": result.error,
        "model_update": record,
    }


class ResearchRequest(BaseModel):
    question: str = Field(min_length=1, max_length=240)
    max_results: int = Field(default=5, ge=1, le=5)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value.strip()


@app.post("/api/research")
def run_research(request: ResearchRequest) -> dict:
    try:
        return research_question(request.question, request.max_results)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
