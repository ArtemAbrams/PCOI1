from dataclasses import dataclass
from typing import Optional, Tuple, List, Literal

Flag = Literal["out", "in"]
Message = Tuple[int, Flag, int]

@dataclass
class Proc:
    uid: int
    send_r: Optional[Message]
    send_l: Optional[Message]
    status: str = "unknown"
    phase: int = 0


def hs_leader_election(n: int, uids: Optional[List[int]] = None) -> tuple[int, int, int, int]:
    """
    Returns:
      (winner_uid, hs_rounds(phases), sync_rounds(time steps), total_messages_sent)
    """
    if n <= 0:
        raise ValueError("n must be positive")

    if uids is None:
        uids = list(range(1, n + 1))

    if len(uids) != n:
        raise ValueError("uids length must match n")
    if len(set(uids)) != n:
        raise ValueError("uids must be unique")

    procs = [Proc(uid=u, send_r=(u, "out", 1), send_l=(u, "out", 1)) for u in uids]

    total_messages = 0
    sync_rounds = 0
    winner_uid: Optional[int] = None

    max_steps = 10 * n * (n.bit_length() + 2)

    for step in range(1, max_steps + 1):
        sync_rounds = step

        out_r = [p.send_r for p in procs]
        out_l = [p.send_l for p in procs]

        total_messages += sum(m is not None for m in out_r)
        total_messages += sum(m is not None for m in out_l)

        recv_from_left = [out_r[(i - 1) % n] for i in range(n)]
        recv_from_right = [out_l[(i + 1) % n] for i in range(n)]

        for i, p in enumerate(procs):
            u = p.uid
            mL = recv_from_left[i]
            mR = recv_from_right[i]

            p.send_r = None
            p.send_l = None

            if mL is not None and mL[1] == "out":
                v, _, h = mL
                if v > u and h > 1:
                    p.send_r = (v, "out", h - 1)
                elif v > u and h == 1:
                    p.send_l = (v, "in", 1)
                elif v == u:
                    p.status = "leader"

            if mR is not None and mR[1] == "out":
                v, _, h = mR
                if v > u and h > 1:
                    p.send_l = (v, "out", h - 1)
                elif v > u and h == 1:
                    p.send_r = (v, "in", 1)
                elif v == u:
                    p.status = "leader"

            if mL is not None and mL[1] == "in":
                v, _, _ = mL
                if v != u:
                    p.send_r = (v, "in", 1)

            if mR is not None and mR[1] == "in":
                v, _, _ = mR
                if v != u:
                    p.send_l = (v, "in", 1)

            if (mL is not None and mR is not None and
                mL[1] == "in" and mR[1] == "in" and
                mL[0] == u and mR[0] == u):
                p.phase += 1
                hop = 2 ** p.phase
                p.send_r = (u, "out", hop)
                p.send_l = (u, "out", hop)

        leaders = [p.uid for p in procs if p.status == "leader"]
        if leaders:
            winner_uid = leaders[0]
            break

    if winner_uid is None:
        raise RuntimeError("Leader was not elected within the safety bound (unexpected).")

    leader_phase = next(p.phase for p in procs if p.uid == winner_uid)
    hs_rounds = leader_phase + 1

    return winner_uid, hs_rounds, sync_rounds, total_messages


def main():
    print("Enter number of processes n:", end=" ", flush=True)
    n = int(input().strip())
    winner_uid, hs_rounds, sync_rounds, total_messages = hs_leader_election(n)

    print(winner_uid)
    print(hs_rounds)
    print(total_messages)

if __name__ == "__main__":
    main()