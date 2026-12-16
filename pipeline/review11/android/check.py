"""Run the release and optical-flow checks on the Android revisions."""
from build import CLIPS, OUT, SCRATCH
import verify

if __name__ == '__main__':
    verify.CLIPS, verify.OUT, verify.SCRATCH = CLIPS, OUT, SCRATCH
    verify.main()
