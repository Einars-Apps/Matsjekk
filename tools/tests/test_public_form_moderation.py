import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_module():
    mod_path = ROOT / 'tools' / 'auto_moderate_submission.py'
    spec = importlib.util.spec_from_file_location('auto_moderate_submission', str(mod_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_public_form_marker_is_not_auto_processed():
    mod = load_module()
    entry = {
        'name': 'Solheim gård',
        'country': 'Norge',
        'municipality': 'Asker',
        'submitted_from': 'public-form',
        'auto_process': 'false',
    }
    body = '```yaml\nsubmitted_from: "public-form"\n```'
    assert mod.is_public_form_submission(entry, body) is True


def test_news_worker_proxy_is_not_treated_as_public_form():
    mod = load_module()
    entry = {'title': 'En artikkel', 'submitted_from': 'worker-proxy'}
    body = 'submitted_from: "worker-proxy"'
    assert mod.is_public_form_submission(entry, body) is False


def test_public_form_main_does_not_approve(tmp_path, monkeypatch):
    mod = load_module()
    output = tmp_path / 'github_output.txt'
    monkeypatch.setenv('GITHUB_OUTPUT', str(output))
    monkeypatch.setenv('ISSUE_NUMBER', '12')
    monkeypatch.setenv('ISSUE_TITLE', '[Suggestion] Solheim gård')
    monkeypatch.setenv('ISSUE_AUTHOR', 'visitor')
    monkeypatch.delenv('GH_TOKEN', raising=False)
    monkeypatch.delenv('GITHUB_REPO', raising=False)
    monkeypatch.setenv(
        'ISSUE_BODY',
        '\n'.join([
            '```yaml',
            'name: "Solheim gård"',
            'country: "Norge"',
            'municipality: "Asker"',
            'website: "https://solheim.example"',
            'submitted_from: "public-form"',
            'auto_process: "false"',
            '```',
        ]),
    )
    assert mod.main() == 0
    text = output.read_text(encoding='utf-8')
    assert 'approved=false' in text
    assert 'public_form=true' in text
    assert 'approved=true' not in text


def test_workflows_do_not_autocommit_public_form_labels():
    moderate = (ROOT / '.github' / 'workflows' / 'auto-moderate-submission.yml').read_text(encoding='utf-8')
    assert moderate.count('submitted_from: "public-form"') >= 3
    assert 'git push' in moderate

    issue_to_pr = (ROOT / '.github' / 'workflows' / 'issue-to-pr.yml').read_text(encoding='utf-8')
    assert "github.event.label.name == 'create-data-pr'" in issue_to_pr
    assert "label.name == 'submission'" not in issue_to_pr
    assert "label.name == 'report'" not in issue_to_pr

    auto_label = (ROOT / '.github' / 'workflows' / 'auto-label-submissions.yml').read_text(encoding='utf-8')
    assert 'git commit' not in auto_label
    assert 'git push' not in auto_label
