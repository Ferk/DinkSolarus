local screen001_static = {}
local depth = require("scripts/dink/depth")
local port_state = require("scripts/dink/port_state")

local function configure_visual(entity)
  local sprite = entity:get_sprite()
  local frame = entity:get_property("dink_frame")
  local state = entity:get_property("dink_state")
  local dink_type = tonumber(entity:get_property("dink_type") or "")

  if sprite ~= nil and frame ~= nil then
    sprite:set_animation("frame_" .. frame)
  end

  if state == "burn" then
    entity:set_enabled(port_state.get_flag("house_burned") == 1)
  end

  if dink_type == 0 and entity.bring_to_back ~= nil then
    if entity.set_drawn_in_y_order ~= nil then
      entity:set_drawn_in_y_order(false)
    end
    entity:bring_to_back()
  elseif dink_type ~= 0 then
    depth.register(entity)
  end

  entity:set_traversable_by("hero", true)
  entity:set_traversable_by("custom_entity", true)
  entity:set_can_traverse("hero", true)
  entity:set_can_traverse("custom_entity", true)
end

function screen001_static.configure(map)
  for entity in map:get_entities("screen001_visual_") do
    configure_visual(entity)
  end
end

return screen001_static
