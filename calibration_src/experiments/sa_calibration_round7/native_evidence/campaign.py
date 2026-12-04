"""Run the signed campaign with the same evidence-backed comparator used for original transcripts and admission."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..seven_runner import campaign as previous
from . import compare

assignments=previous.assignments


def native_actions(folder,edition,journal_hash):
    return bind(previous.base.transcript_actions,adjudicate=compare)(folder,edition,journal_hash)


job=bind(previous.base.worker,normal_trial=previous.trial,transcript_trial=previous.transcript_trial,transcript_actions=native_actions)
_worker=bind(previous.worker,run_job=job)


def worker(work,edition,cap):
    return _worker(work,edition,cap)


def environment(edition):
    result=previous.environment(edition)
    for name in ("source","sleep","compare","gate","campaign","register","measure"):
        file="native_evidence/"+name+".py"
        result["runner_sources"][file]=previous.original.sha(previous.original.HERE/file)
    result["policy_revision"]+=", witnessed original automatic-card and monster-phase rules v1"
    return result


if __name__=="__main__":
    bind(previous.main,worker=worker,environment=environment)()
