local directions = {}

directions.default_solarus8 = 6

directions.solarus8_to_dink = {
  [0] = 6,
  [1] = 9,
  [2] = 8,
  [3] = 7,
  [4] = 4,
  [5] = 1,
  [6] = 2,
  [7] = 3,
}

directions.dink_to_solarus8 = {
  [6] = 0,
  [9] = 1,
  [8] = 2,
  [7] = 3,
  [4] = 4,
  [1] = 5,
  [2] = 6,
  [3] = 7,
}

directions.vector_by_solarus8 = {
  [0] = { x = 1, y = 0 },
  [1] = { x = 1, y = -1 },
  [2] = { x = 0, y = -1 },
  [3] = { x = -1, y = -1 },
  [4] = { x = -1, y = 0 },
  [5] = { x = -1, y = 1 },
  [6] = { x = 0, y = 1 },
  [7] = { x = 1, y = 1 },
}

directions.angle_by_solarus8 = {
  [0] = 0,
  [1] = 0.3217505543966422,
  [2] = math.pi / 2,
  [3] = math.pi - 0.3217505543966422,
  [4] = math.pi,
  [5] = math.pi + 0.3217505543966422,
  [6] = 3 * math.pi / 2,
  [7] = 2 * math.pi - 0.3217505543966422,
}

function directions.from_delta(dx, dy)
  if dx > 0 and dy < 0 then
    return 1
  elseif dx == 0 and dy < 0 then
    return 2
  elseif dx < 0 and dy < 0 then
    return 3
  elseif dx < 0 and dy == 0 then
    return 4
  elseif dx < 0 and dy > 0 then
    return 5
  elseif dx == 0 and dy > 0 then
    return 6
  elseif dx > 0 and dy > 0 then
    return 7
  end

  return 0
end

function directions.get_dink_direction(solarus8)
  return directions.solarus8_to_dink[solarus8] or 2
end

function directions.get_cast_animation_direction(solarus8)
  local dink_direction = directions.get_dink_direction(solarus8)

  if dink_direction == 1 or dink_direction == 7 then
    return directions.dink_to_solarus8[4]
  elseif dink_direction == 3 or dink_direction == 9 then
    return directions.dink_to_solarus8[6]
  end

  return solarus8
end

function directions.get_projectile_angle(solarus8)
  return directions.angle_by_solarus8[solarus8] or 0
end

function directions.get_spawn_offset(solarus8)
  local dink_direction = directions.get_dink_direction(solarus8)

  if dink_direction == 1 or dink_direction == 7 then
    return -30, 0
  elseif dink_direction == 3 or dink_direction == 9 then
    return 30, 0
  end

  return 0, 0
end

return directions
