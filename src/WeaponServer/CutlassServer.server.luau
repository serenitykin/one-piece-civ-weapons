--!strict
-- Authority for the cutlass: hands it out, keeps the rhythm of the combo, decides who is hit.
-- A client only says "slash number n, that way, after this one".
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local weapons = ReplicatedStorage:WaitForChild("Weapons")
local C = require(weapons:WaitForChild("Cutlass")) :: any
local canSee = (require(weapons:WaitForChild("Flintlock")) :: any).canSee

local function remote(name: string): RemoteEvent
	local new = weapons:FindFirstChild(name) or Instance.new("RemoteEvent")
	new.Name = name
	new.Parent = weapons
	return new :: RemoteEvent
end
local request, notify = remote("CutlassRequest"), remote("CutlassNotify")

type Combo = { last: number, readyAt: number }
local combos: { [Player]: Combo } = {}

local function holding(character: Model): boolean
	local tool = character:FindFirstChildOfClass("Tool")
	return tool ~= nil and tool:GetAttribute("Weapon") == C.name
end

-- Everybody alive in front of the blade who has not been cut by this swing yet.
local function cut(character: Model, root: BasePart, dir: Vector3, swing: any, already: { [Model]: boolean }): { Vector3 }
	local params = OverlapParams.new()
	params.FilterDescendantsInstances = { character }
	local points = {}
	local reach = C.reach + (if swing == C.swings[1] then 0 else C.chained)
	for _, part in workspace:GetPartBoundsInRadius(root.Position, reach + C.height, params) do
		local model = part:FindFirstAncestorOfClass("Model")
		local humanoid = model and model:FindFirstChildOfClass("Humanoid")
		local body = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not model or not humanoid or not body or already[model] or humanoid.Health <= 0 then
			continue
		end
		local to = body.Position - root.Position
		local flat = to * Vector3.new(1, 0, 1)
		if flat.Magnitude > reach or math.abs(to.Y) > C.height then
			continue
		elseif flat.Magnitude > 1.5 and flat.Unit:Dot(dir) < math.cos(math.rad(swing.half)) then
			continue
		elseif not canSee(character, model, reach * 2) then
			continue -- a wall between
		end
		already[model] = true
		table.insert(points, body.Position - to.Unit * 0.8 + Vector3.new(0, 0.5, 0))
		if C.hurtsPlayers or not Players:GetPlayerFromCharacter(model) then
			humanoid:TakeDamage(swing.damage)
			if not body.Anchored then
				body:ApplyImpulse((dir + Vector3.new(0, 0.25, 0)) * swing.push * body.AssemblyMass)
			end
		end
	end
	return points
end

request.OnServerEvent:Connect(function(player: Player, index: any, dir: any, chosen: any)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not character or not humanoid or not root or humanoid.Health <= 0 or humanoid.Sit or not holding(character) then
		return
	elseif type(index) ~= "number" or not C.swings[index] or typeof(dir) ~= "Vector3" or dir ~= dir then
		return
	end
	local flat = dir * Vector3.new(1, 0, 1)
	if flat.Magnitude < 0.01 or flat.Magnitude > 1e4 then
		return
	end
	flat = flat.Unit
	local now = os.clock()
	local combo = combos[player] or { last = 0, readyAt = 0 }
	combos[player] = combo
	local follows = index == combo.last + 1 and now <= combo.readyAt + C.chain + C.jitter
	if now < combo.readyAt - C.jitter or not (index == 1 or follows) then
		return
	end
	local swing = C.swings[index]
	-- Counting from the time it was due keeps early requests from adding up to a faster combo.
	local began = math.max(now, combo.readyAt)
	combo.last = index % #C.swings
	combo.readyAt = began + C.length(index) + (if index == #C.swings then C.finished else 0)
	notify:FireAllClients("swing", character, index, flat, workspace:GetServerTimeNow())

	local target: BasePart? = nil
	if typeof(chosen) == "Instance" and chosen:IsA("Model") and chosen ~= character and chosen:FindFirstChildOfClass("Humanoid") then
		local body = chosen:FindFirstChild("HumanoidRootPart") :: BasePart?
		target = if body and (body.Position - root.Position).Magnitude < C.assist * 1.5 then body else nil
	end

	local already: { [Model]: boolean } = {}
	for i, share in { 0.35, 0.7, 1 } do -- three looks during the cut, so fast runners are not skipped
		task.delay(swing.windup + swing.cut * share, function()
			if player.Character ~= character or humanoid.Health <= 0 or not root:IsDescendantOf(workspace) or not holding(character) then
				return
			end
			local points = cut(character, root, C.towards(root, flat, target), swing, already)
			if #points > 0 then
				notify:FireAllClients("hit", character, index, points)
			elseif i == 3 and next(already) == nil then
				combo.readyAt += C.missed
				combo.last = 0
				notify:FireClient(player, "missed", character)
			end
		end)
	end
end)

-- Handing it out: everyone starts with one -------------------------------------------------------------
-- The model joins here once it is in the place: ReplicatedStorage.Weapons.CutlassTool, a Tool with a Handle.
local function newTool(): Tool
	local ready = weapons:FindFirstChild("CutlassTool")
	local tool = if ready then ready:Clone() :: Tool else Instance.new("Tool")
	if not ready then
		tool.RequiresHandle = false
	end
	tool.Name, tool.ToolTip, tool.CanBeDropped = C.name, "Click three times for a combo", false
	tool:SetAttribute("Weapon", C.name)
	CollectionService:AddTag(tool, C.name)
	return tool
end

local function give(player: Player)
	local backpack = player:FindFirstChildOfClass("Backpack")
	local character = player.Character
	if backpack and not backpack:FindFirstChild(C.name) and not (character and holding(character)) then
		newTool().Parent = backpack
	end
end

local function added(player: Player)
	player.ChildAdded:Connect(function(child)
		if child:IsA("Backpack") then -- a new body comes with an empty one
			task.defer(give, player)
		end
	end)
	give(player)
end
Players.PlayerAdded:Connect(added)
Players.PlayerRemoving:Connect(function(player)
	combos[player] = nil
end)
for _, player in Players:GetPlayers() do
	task.spawn(added, player)
end
