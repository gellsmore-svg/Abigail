# Saving a mind, bringing it back, and moving it

A backup is one file. It holds the mind's records. It is not encrypted. On this computer its permissions stop other accounts reading it. Once the file is copied somewhere else, those permissions do not travel with it. Keep the file where you would keep the mind itself.

The file is written completely and then named. A copy that fails does not leave a file of that name, and the mind does not say that it was saved.

## Save

```
abigail backup FILE
```

This does not change the mind's identity, and this installation goes on being the one that may claim work. You can save again later. Each file is the mind as it was at that time. Bringing an earlier file back drops what was recorded after it. A backup is not a promise that nothing will be lost between saves.

What the file contains, and what it leaves out, is written in `checkpoint.json` inside it. The record logs are held still while that is written. Indexes that can be rebuilt are left out. Open turns and launch files are left out, because the next launch writes them again. A conversation that has been taken in is in the record log. A file that is still only in the inbox is not in the backup.

An older backup, from before these checkpoints, can still be brought back.

## Bring back

```
abigail restore FILE --as NAME
```

This fills an empty place. It does not write over a mind that is already there. The copy does not claim work: it does not take up a task, change one, or carry out an external effect that this fence covers. Reading it, and catching the tasks up with the cognitive log, still work. Not every write is covered by the fence. Check it, and run `abigail setup` if this installation does not yet have the suppliers that mind was using.

If the original installation is not running, you can then say so:

```
abigail --mind NAME activate --recovery
```

That records your statement, and brings the tasks up to the cognitive log before the copy may claim work. If the tasks cannot be brought up, the copy stays unable to claim work. The statement does not discover whether the original has in fact stopped. Use it when the original computer is lost. If that computer is still running the mind, use a move instead of this.

A backup is refused, and nothing is written, when it is damaged, unfinished, or from a different version of Abigail or a different set of suppliers. The mind you saved from is left as it was, and it can still claim work.

Paths in the mind's settings, such as an exchange folder, are the paths of the computer that saved it. On another computer, connect the folder again if that path is not there.

## Move

```
abigail migrate FILE --as NAME
```

This saves the mind, brings it back under NAME unable to claim work, brings the tasks up to the cognitive log, records that this installation has handed the mind over, and only then lets NAME claim work. Restarting either one does not undo that. This installation will not take the work back with `activate --recovery`.

This is a record on the two folders this command can see. It does not stop a copy on a computer it cannot reach.

If the command stops after the handover and before NAME is allowed to claim work, neither should claim work. Let NAME go on when it is ready. Do not start the work again on the one that handed it over.

A move is for this same version of Abigail. It keeps the mind's identity, what it has understood, what may leave it, and the work that is still open. Work that was finished is not done again. An external effect that had already completed is not sent again.

## What this does not do

It does not branch a mind, start one from a seed, or keep two installations continuously in step. A later increment can begin from the commit positions in the checkpoint. It does not encrypt the file.
