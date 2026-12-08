import json
from pathlib import Path


class StoryPlayer:
    def __init__(self, path, start_id=None, state=None):
        self.path = Path(path)
        self.nodes = json.loads(self.path.read_text(encoding='utf-8-sig'))
        if not isinstance(self.nodes, list) or not self.nodes:
            raise ValueError(f'Empty or invalid script: {self.path}')
        self.index = {node['ID']: node for node in self.nodes}
        if len(self.index) != len(self.nodes):
            raise ValueError(f'Duplicate ID: {self.path}')
        self.current_id = start_id or self.nodes[0]['ID']
        if self.current_id not in self.index:
            raise ValueError(f'Unknown start ID: {self.current_id}')
        self.state = state if state is not None else {}
        self.history = []
        self.finished = False

    @property
    def current(self):
        return self.index[self.current_id]

    def advance(self, choice=None, timeout=False):
        if self.finished:
            return False
        node = self.current
        target = node.get('next')
        changed = None
        if timeout:
            target = node['timeout_next']
        elif node.get('event') == 'conditional_branch':
            key = node['condition_variable']
            target = node['condition_next'][self.state[key]]
        elif isinstance(target, list):
            if choice is None or not 0 <= choice < len(target):
                raise ValueError('Select a valid choice first.')
            if node.get('choice_variable'):
                key = node['choice_variable']
                changed = (key, key in self.state, self.state.get(key))
                self.state[key] = node['choice_values'][choice]
            target = target[choice]
        if target is None:
            self.finished = True
            return False
        if target not in self.index:
            raise ValueError(f'Unknown next ID: {target}')
        self.history.append((self.current_id, changed))
        self.current_id = target
        return True

    def back(self):
        if self.finished:
            self.finished = False
            return True
        if not self.history:
            return False
        self.current_id, changed = self.history.pop()
        if changed:
            key, existed, value = changed
            if existed:
                self.state[key] = value
            else:
                self.state.pop(key, None)
        return True

    def checkpoint(self):
        # Do not replay scored or timed events by going back.
        self.history.clear()
