import json
import time
import os
import uuid
from datetime import datetime, timezone


LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output', 'run_logs.json')
MAX_ENTRIES = 100


class RunLogger:
    """Structured pipeline run logger. Persists to output/run_logs.json."""

    def __init__(self):
        self.run_id = datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:4]
        self.start_time = datetime.now(timezone.utc)
        self.steps = []
        self._step_times = {}

    def start_step(self, name):
        self._step_times[name] = time.time()

    def end_step(self, name, status, details=''):
        duration = round(time.time() - self._step_times.pop(name, time.time()), 2)
        self.steps.append({
            'name': name,
            'status': status,
            'duration_s': duration,
            'details': str(details),
            'timestamp': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'),
        })

    def finish(self, success, summary=None, error=None):
        end = datetime.now(timezone.utc)
        total = round((end - self.start_time).total_seconds(), 2)
        record = {
            'run_id': self.run_id,
            'start_time': self.start_time.strftime('%Y-%m-%dT%H:%M:%S'),
            'end_time': end.strftime('%Y-%m-%dT%H:%M:%S'),
            'total_duration_s': total,
            'success': success,
            'steps': self.steps,
            'summary': summary or {},
            'error': str(error) if error else None,
        }
        self._append(record)
        return record

    def _append(self, record):
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        logs = []
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, 'r') as f:
                    logs = json.load(f)
            except (json.JSONDecodeError, IOError):
                logs = []
        logs.append(record)
        if len(logs) > MAX_ENTRIES:
            logs = logs[-MAX_ENTRIES:]
        with open(LOG_FILE, 'w') as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)

    @staticmethod
    def get_history(limit=50):
        if not os.path.exists(LOG_FILE):
            return []
        try:
            with open(LOG_FILE, 'r') as f:
                logs = json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
        return logs[-limit:][::-1]

    @staticmethod
    def get_run(run_id):
        if not os.path.exists(LOG_FILE):
            return None
        try:
            with open(LOG_FILE, 'r') as f:
                logs = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
        for r in logs:
            if r['run_id'] == run_id:
                return r
        return None
