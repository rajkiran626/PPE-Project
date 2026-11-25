class FrameSampler:
    """Returns True only for frames that should be processed."""

    def __init__(self, sample_rate: int = 5):
        self.sample_rate = max(1, sample_rate)

    def should_process(self, frame_index: int) -> bool:
        return frame_index % self.sample_rate == 0
