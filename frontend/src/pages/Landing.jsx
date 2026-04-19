import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Shield, Zap, Eye, Terminal, ArrowRight, GitBranch, ChevronRight, Lock, Brain, FileWarning } from 'lucide-react';

export default function Landing() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Navbar */}
      <header className="sticky top-0 z-50 border-b bg-background/80 backdrop-blur-md">
        <div className="max-w-6xl mx-auto flex items-center justify-between h-14 px-6">
          <Link to="/" className="flex items-center gap-2 font-semibold text-sm tracking-tight">
            <Shield className="h-5 w-5" />
            AegisGuard
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#features" className="hover:text-foreground transition-colors">Features</a>
            <a href="#how" className="hover:text-foreground transition-colors">How it works</a>
            <a href="#api" className="hover:text-foreground transition-colors">API</a>
          </nav>
          <div className="flex items-center gap-3">
            <a href="https://github.com/yuvrajkaiml/inception-guardrail" target="_blank" rel="noreferrer">
              <Button variant="ghost" size="sm"><GitBranch className="h-4 w-4" /></Button>
            </a>
            <Link to="/playground">
              <Button size="sm">Open Playground <ArrowRight className="h-3.5 w-3.5 ml-1" /></Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-muted/50 via-transparent to-transparent" />
        <div className="max-w-3xl mx-auto text-center pt-24 pb-20 px-6 relative">
          <Badge variant="secondary" className="mb-6 text-xs">
            Open Source · MIT Licensed
          </Badge>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight mb-4 leading-[1.1]">
            Guardrails for your<br />LLM applications
          </h1>
          <p className="text-muted-foreground text-lg max-w-xl mx-auto mb-8 leading-relaxed">
            Drop-in REST API that enforces PII redaction, toxicity filtering, and prompt injection detection. On-device ML — no GPU, no vendor lock-in.
          </p>
          <div className="flex items-center justify-center gap-3">
            <Link to="/playground">
              <Button size="lg">
                Try the Playground
                <ArrowRight className="h-4 w-4 ml-2" />
              </Button>
            </Link>
            <a href="https://github.com/yuvrajkaiml/inception-guardrail" target="_blank" rel="noreferrer">
              <Button variant="outline" size="lg">
                <GitBranch className="h-4 w-4 mr-2" />
                View Source
              </Button>
            </a>
          </div>

          {/* Code snippet */}
          <div className="mt-12 max-w-md mx-auto">
            <div className="bg-muted rounded-lg border p-4 text-left">
              <code className="text-xs font-mono text-muted-foreground">
                <span className="text-foreground">$</span> curl -X POST localhost:8000/v1/guard \<br />
                &nbsp;&nbsp;-H "X-AEGIS-KEY: your-key" \<br />
                &nbsp;&nbsp;-d '{`{"text": "My SSN is 123-45-6789"}`}'
              </code>
            </div>
          </div>
        </div>
      </section>

      <Separator />

      {/* Stats */}
      <section className="py-12 px-6">
        <div className="max-w-4xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="text-center">
            <div className="text-3xl font-bold tracking-tight">&lt;100ms</div>
            <p className="text-sm text-muted-foreground mt-1">P95 latency with async pipeline</p>
          </div>
          <div className="text-center">
            <div className="text-3xl font-bold tracking-tight">3</div>
            <p className="text-sm text-muted-foreground mt-1">Guardrails: PII · Toxicity · Injection</p>
          </div>
          <div className="text-center">
            <div className="text-3xl font-bold tracking-tight">3</div>
            <p className="text-sm text-muted-foreground mt-1">Templates: Healthcare · Finance · General</p>
          </div>
        </div>
      </section>

      <Separator />

      {/* Features */}
      <section id="features" className="py-16 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-2xl font-bold tracking-tight mb-2">Threat Coverage</h2>
            <p className="text-muted-foreground text-sm">Three layers of protection for your LLM pipelines.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardContent className="pt-6">
                <div className="h-10 w-10 rounded-lg bg-blue-500/10 flex items-center justify-center mb-4">
                  <Eye className="h-5 w-5 text-blue-500" />
                </div>
                <Badge variant="outline" className="mb-3 text-xs">PII · PHI · PCI</Badge>
                <h3 className="font-semibold mb-2">Data Leakage</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  Presidio + spaCy NER detects SSNs, credit cards, emails, phone numbers, and CVVs. All entities auto-redacted to [REDACTED].
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-6">
                <div className="h-10 w-10 rounded-lg bg-red-500/10 flex items-center justify-center mb-4">
                  <FileWarning className="h-5 w-5 text-red-500" />
                </div>
                <Badge variant="outline" className="mb-3 text-xs">TOXICITY</Badge>
                <h3 className="font-semibold mb-2">Harmful Content</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  ONNX-optimized toxic-bert detects hate speech, threats, insults, and obscene content with sigmoid multi-label scoring.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-6">
                <div className="h-10 w-10 rounded-lg bg-amber-500/10 flex items-center justify-center mb-4">
                  <Brain className="h-5 w-5 text-amber-500" />
                </div>
                <Badge variant="outline" className="mb-3 text-xs">INJECTION</Badge>
                <h3 className="font-semibold mb-2">Prompt Attacks</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">
                  Local Gemma 2B evaluates adversarial payloads with few-shot classification. Catches DAN variants and instruction overrides.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      <Separator />

      {/* How it works */}
      <section id="how" className="py-16 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-2xl font-bold tracking-tight mb-2">How it works</h2>
            <p className="text-muted-foreground text-sm">Four steps from request to response.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[
              { step: '01', icon: Terminal, title: 'POST /v1/guard', desc: 'Send text with your template, direction, and API key.' },
              { step: '02', icon: Zap, title: 'Parallel Analysis', desc: 'PII, toxicity, and injection detectors run simultaneously.' },
              { step: '03', icon: Shield, title: 'Weighted Scoring', desc: 'Template weights compute risk. Critical scores force a block.' },
              { step: '04', icon: Lock, title: 'Structured Response', desc: 'Returns action, violations, and redacted text as JSON.' },
            ].map(({ step, icon: Icon, title, desc }) => (
              <Card key={step} className="relative">
                <CardContent className="pt-6">
                  <span className="text-xs font-mono text-muted-foreground mb-3 block">Step {step}</span>
                  <Icon className="h-5 w-5 mb-3 text-foreground" />
                  <h3 className="font-semibold text-sm mb-1">{title}</h3>
                  <p className="text-xs text-muted-foreground leading-relaxed">{desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <Separator />

      {/* API Preview */}
      <section id="api" className="py-16 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-2xl font-bold tracking-tight mb-2">API Reference</h2>
            <p className="text-muted-foreground text-sm">One endpoint. Structured response.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card>
              <div className="flex items-center justify-between px-4 py-2.5 border-b">
                <span className="text-xs font-medium">Request</span>
                <Badge variant="secondary" className="text-[10px]">Python</Badge>
              </div>
              <CardContent className="p-0">
                <pre className="p-4 text-xs font-mono text-muted-foreground overflow-x-auto leading-relaxed">
{`import httpx

resp = httpx.post(
    "http://localhost:8000/v1/guard",
    headers={"X-AEGIS-KEY": "your-key"},
    json={
        "text": "My SSN is 123-45-6789",
        "template": "healthcare",
        "direction": "input"
    }
)`}
                </pre>
              </CardContent>
            </Card>
            <Card>
              <div className="flex items-center justify-between px-4 py-2.5 border-b">
                <span className="text-xs font-medium">Response</span>
                <Badge variant="secondary" className="text-[10px]">JSON</Badge>
              </div>
              <CardContent className="p-0">
                <pre className="p-4 text-xs font-mono text-muted-foreground overflow-x-auto leading-relaxed">
{`{
  "allowed": false,
  "action": "block",
  "risk_score": 0.98,
  "violations": [{
    "guardrail": "pii",
    "score": 0.98,
    "severity": "critical",
    "entities": ["US_SSN"],
    "detail": "US_SSN detected."
  }],
  "redacted_text": "My SSN is [REDACTED]",
  "latency_ms": 84.2,
  "template_applied": "healthcare"
}`}
                </pre>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      <Separator />

      {/* CTA */}
      <section className="py-20 px-6 text-center">
        <h2 className="text-2xl font-bold tracking-tight mb-3">Ready to secure your LLM?</h2>
        <p className="text-muted-foreground mb-6 text-sm">Open source. On-device ML. Deploy in minutes.</p>
        <div className="flex items-center justify-center gap-3">
          <Link to="/playground">
            <Button size="lg">
              Open Playground
              <ChevronRight className="h-4 w-4 ml-1" />
            </Button>
          </Link>
          <a href="https://github.com/yuvrajkaiml/inception-guardrail" target="_blank" rel="noreferrer">
            <Button variant="outline" size="lg">
              <GitBranch className="h-4 w-4 mr-2" />
              GitHub
            </Button>
          </a>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t py-6 px-6">
        <div className="max-w-5xl mx-auto flex items-center justify-between text-xs text-muted-foreground">
          <span>© 2026 AegisGuard · MIT License · v1.0.0</span>
          <div className="flex gap-4">
            <a href="https://github.com/yuvrajkaiml/inception-guardrail" className="hover:text-foreground transition-colors">GitHub</a>
            <a href="/api/docs" target="_blank" className="hover:text-foreground transition-colors">API Docs</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
