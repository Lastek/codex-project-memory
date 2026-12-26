import Base
import ./policy.bend as P
import ./LAWS.bend as Laws

def Laws.publish_draft():
  {==}

def Laws.republish():
  {==}

def Laws.archive_final(events, before):
  match events:
    case Nil{}:
      {==}
    case Con{P.Publish{}, tail}:
      Laws.archive_final(tail, before)
    case Con{P.Archive{}, tail}:
      Laws.archive_final(tail, before)
