-- agent_memories.sql
-- Persistent, scored learning for the agent — what it knows about the user.
--
-- All entries start as PENDING. The user confirms/corrects them.
-- Once CONFIRMED, the agent checks this before making decisions.
-- This is how the agent learns from corrections and doesn't repeat mistakes.

CREATE TABLE IF NOT EXISTS agent_memories (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  
  -- What was learned
  memory_content TEXT NOT NULL,
  
  -- Type of knowledge
  memory_type TEXT NOT NULL CHECK (
    memory_type IN (
      'observation',        -- "The user skips gym on Mondays"
      'pattern',            -- "Junk food → low sleep next day"
      'constraint',         -- "Can't take meds at work"
      'preference',         -- "Prefers playful accountability"
      'correction',         -- "Actually I don't do that anymore"
      'failure',            -- "I forgot to log meds yesterday"
      'decision'            -- "The user decided to cut phone time by 30m/day"
    )
  ),
  
  -- Confidence this is accurate (0.0 = guess, 1.0 = certain)
  confidence REAL NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
  
  -- How was it known?
  provenance TEXT NOT NULL CHECK (
    provenance IN (
      'observed',           -- The agent saw it in logged data
      'inferred',           -- The agent inferred from multiple data points
      'user_stated',        -- The user told the agent directly
      'system_derived'      -- The agent calculated/detected it
    )
  ),
  
  -- Review state machine
  review_status TEXT NOT NULL DEFAULT 'pending' CHECK (
    review_status IN (
      'pending',            -- Waiting for user confirmation
      'confirmed',          -- The user checked it; it's true → can use in decisions
      'disputed',           -- The user said "not quite"; see correction_note
      'rejected',           -- The user said "no, that's wrong"
      'stale'               -- Was true, probably not anymore
    )
  ),
  
  -- Can the agent use this to shape its behavior? (tone, approach, style)
  -- e.g., "The user prefers playful accountability" → changes HOW the agent acts
  can_use_as_instruction BOOLEAN NOT NULL DEFAULT 0,
  
  -- Can the agent reference this as evidence? (patterns, facts, observations)
  -- e.g., "The user skipped gym 3 Mondays" → changes WHAT the agent says
  can_use_as_evidence BOOLEAN NOT NULL DEFAULT 0,
  
  -- DEPRECATED: use can_use_as_instruction / can_use_as_evidence instead
  can_use_for_decisions BOOLEAN NOT NULL DEFAULT 0,
  
  -- Should the agent ask before using this? (for sensitive topics)
  requires_confirmation BOOLEAN NOT NULL DEFAULT 0,
  
  -- Cross-domain reference
  -- If discovered in health_log, link back to it
  -- If related to a person, link to events.id
  related_item_type TEXT CHECK (
    related_item_type IN ('health_log', 'item', 'event', 'contact', 'note')
  ),
  related_item_id INTEGER,
  
  -- Timeline
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  reviewed_at TEXT,
  
  -- Audit trail
  reviewed_by TEXT,  -- 'user' | 'system'
  
  -- If disputed/rejected, what was the issue?
  correction_note TEXT,
  
  -- Lifecycle
  lifecycle_status TEXT NOT NULL DEFAULT 'active' CHECK (
    lifecycle_status IN ('active', 'archived', 'superseded')
  ),
  
  -- Session tracking (for debugging)
  session_id TEXT,
  message_id TEXT
);

CREATE INDEX idx_agent_memories_status ON agent_memories(review_status, lifecycle_status);
CREATE INDEX idx_agent_memories_confirmed ON agent_memories(
  review_status, can_use_as_instruction, can_use_as_evidence
) WHERE lifecycle_status = 'active';
CREATE INDEX idx_agent_memories_type ON agent_memories(memory_type);
CREATE INDEX idx_agent_memories_created ON agent_memories(created_at DESC);
