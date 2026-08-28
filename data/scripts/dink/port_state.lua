local port_state = {
  globals = {},
  story_flags = {},
  sprite_sequences = {},
  inventory = {},
}

function port_state.initialize()
  port_state.globals = {
    strength = 3,
    defense = 0,
    magic = 0,
    gold = 0,
    experience = 0,
    level = 1,
    story = 0,
    pig_story = 0,
  }

  port_state.story_flags = {}
  port_state.sprite_sequences = {}
  port_state.inventory = {
    items = {},
    order = {},
    equipped_item = nil,
  }
end

function port_state.get_flag(name)
  return port_state.story_flags[name] or 0
end

function port_state.set_flag(name, value)
  port_state.story_flags[name] = value
end

return port_state
