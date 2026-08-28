local depth = {}

local entries_by_map = setmetatable({}, { __mode = "k" })

local function get_entries(map)
  local entries = entries_by_map[map]
  if entries == nil then
    entries = {}
    entries_by_map[map] = entries
  end
  return entries
end

function depth.register(entity, options)
  options = options or {}
  local map = entity:get_map()
  local entries = get_entries(map)

  if entity.set_drawn_in_y_order ~= nil then
    entity:set_drawn_in_y_order(false)
  end

  entries[#entries + 1] = {
    entity = entity,
    y_offset = options.y_offset or 0,
    order = #entries + 1,
  }
end

function depth.update(map)
  local entries = get_entries(map)
  local active = {}

  for _, entry in ipairs(entries) do
    if entry.entity:exists() then
      local _, y = entry.entity:get_position()
      entry.depth_y = y + entry.y_offset
      active[#active + 1] = entry
    end
  end

  table.sort(active, function(a, b)
    if a.depth_y == b.depth_y then
      return a.order < b.order
    end
    return a.depth_y < b.depth_y
  end)

  for _, entry in ipairs(active) do
    if entry.entity.bring_to_front ~= nil then
      entry.entity:bring_to_front()
    end
  end
end

return depth
