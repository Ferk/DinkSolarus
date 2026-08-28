local directions = require("scripts/dink/directions")

local player_state = {
  facing8 = directions.default_solarus8,
  moving = false,
}

function player_state.set_facing8(direction8)
  player_state.facing8 = direction8
end

function player_state.get_facing8()
  return player_state.facing8
end

function player_state.set_moving(moving)
  player_state.moving = moving
end

function player_state.is_moving()
  return player_state.moving
end

return player_state
