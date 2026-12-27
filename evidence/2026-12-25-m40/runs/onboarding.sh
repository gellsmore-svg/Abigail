#!/bin/bash
# onboarding as the guide says, with the installed package and real hosts. The person is invented.
S=$SCRATCH; M=/dev/shm/dm40/live; rm -rf $M; mkdir -p $M/pk $M/project; for v in $(env | grep -oE "^(ABIGAIL|PYTHON)[^=]*"); do unset $v; done
export DIGITAL_MIND_ROOT=$M/root ABIGAIL_HOME=$M/minds; tar xzf /dev/shm/dm40/out/rc/digital-mind-0.4.0-linux-x64.tar.gz -C $M/pk; $M/pk/*/install.sh --no-path > $M/i.txt; rm -rf $M/pk
export PATH=$M/root/bin:$PATH; abigail new personal --domain "Restoring a wooden rowing boat" --participant Rowan >/dev/null
abigail new work --domain "Paid work" --participant Rowan >/dev/null; cd $M/project
say(){ echo; echo "### $1"; shift; /usr/bin/time -f "%es" timeout 170 abigail "$@" </dev/null 2>&1; }
say "1a" claude -p "I'm restoring an old rowing boat. I think the hull is larch, and it leaks at the stern when it rains. I want it on the water by May."
say "1b" claude --continue -p "Before I buy planks I have to find out how thick the old ones are. The weather is awful today, by the way."
say "2 new session" claude -p "Where had we got to, and what is still open?"
(say "work mind" --mind work claude -p "What do you know about my boat?") > $M/w.txt &
(cd $M; mkdir -p cx; cd cx; git init -q; say "codex" codex exec --skip-git-repo-check "What wood do I think the hull is, and what must I find out before buying planks?") > $M/c.txt &
say "3 correction" claude --continue -p "I was wrong about the wood: a joiner looked at it and it's oak, not larch. What does that change?"
wait; cat $M/w.txt $M/c.txt; echo; abigail journal; abigail tasks; digital-mind status
