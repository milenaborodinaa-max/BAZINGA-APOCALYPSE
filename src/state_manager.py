class StateManager:
    def __init__(self, initial_state):
        self._current = initial_state

    @property
    def current(self):
        return self._current

    def change(self, new_state):
        self._current = new_state
