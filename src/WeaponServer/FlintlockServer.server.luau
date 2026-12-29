--!strict
-- Authority for the flintlock: hands it out, checks every aim and shot, decides hits, slows and wounds.
-- A client only says "sights up", "I am on this target", "fire at this point" and "gun down".
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local weapons = ReplicatedStorage:WaitForChild("Weapons")
local C = require(weapons:WaitForChild("Flintlock")) :: any
local Targeting = require(ReplicatedStorage:WaitForChild("ElasticAbilities"):WaitForChild("Targeting")) :: any

local function remote(name: string): RemoteEvent
	local found = weapons:FindFirstChild(name)
	if found then
		return found :: RemoteEvent
	end
	local new = Instance.new("RemoteEvent")
	new.Name = name
	new.Parent = weapons
	return new
end
local request, notify = remote("FlintlockRequest"), remote("FlintlockNotify")

type Aim = { character: Model, humanoid: Humanoid, since: number, target: Model?, targetSince: number?, seenAt: number, links: { RBXScriptConnection } }
local aims: { [Player]: Aim } = {}
local readyAt: { [Player]: number } = {}

-- Slowing -----------------------------------------------------------------------------------------
-- The strongest reason counts. SlowScale is the published result; ElasticAbilityServer follows it
-- by itself while a gear or Haki is on, because it owns walking speed then.
local slows: { [Model]: { aim: number?, hit: any } } = setmetatable({}, { __mode = "k" }) :: any

local function applySlow(character: Model)
	local reasons = slows[character]
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not reasons or not humanoid then
		return
	end
	local hit = reasons.hit
	local held = if hit and os.clock() < hit.till then hit.scale else 1
	local old, new = character:GetAttribute("SlowScale") or 1, math.min(reasons.aim or 1, held)
	if old == new then
		return
	end
	character:SetAttribute("SlowScale", if new < 1 then new else nil)
	if not (character:GetAttribute("GearSecond") or character:GetAttribute("GearThird") or character:GetAttribute("Haki")) then
		humanoid.WalkSpeed = humanoid.WalkSpeed / old * new
	end
end

local function reasonsOf(character: Model): any
	local reasons = slows[character]
	if not reasons then
		reasons = {}
		slows[character] = reasons
	end
	return reasons
end

local function slowDown(character: Model, effect: any)
	local reasons = reasonsOf(character)
	local slow = C.addSlow(reasons.hit, os.clock(), effect.slow, effect.seconds)
	if not slow then
		return
	end
	reasons.hit = slow
	character:SetAttribute("SlowedUntil", workspace:GetServerTimeNow() + slow.till - os.clock()) -- for the look
	applySlow(character)
	task.delay(slow.till - os.clock() + 0.02, function()
		if reasons.hit == slow then
			applySlow(character)
		end
	end)
end

-- Aiming --------------------------------------------------------------------------------------------
local function holding(character: Model): Tool?
	local tool = character:FindFirstChildOfClass("Tool")
	return if tool and tool:GetAttribute("Weapon") == C.name then tool else nil
end

local function warn_(aim: Aim, on: boolean)
	local victim = aim.target and Players:GetPlayerFromCharacter(aim.target)
	if victim then
		notify:FireClient(victim, "watched", aim.character, on)
	end
end

local function setTarget(aim: Aim, target: Model?)
	if aim.target == target then
		return
	end
	warn_(aim, false)
	aim.target = target
	aim.targetSince = if target then os.clock() else nil
	aim.seenAt = os.clock()
	local mark = aim.character:FindFirstChild("FlintTarget") -- so every client can point the arm at it
	if not mark then
		mark = Instance.new("ObjectValue")
		mark.Name = "FlintTarget"
		mark.Parent = aim.character
	end
	(mark :: ObjectValue).Value = target
	aim.character:SetAttribute("FlintLockAt", if target then workspace:GetServerTimeNow() + C.lockTime else nil)
	warn_(aim, true)
end

local function lower(player: Player)
	local aim = aims[player]
	if not aim then
		return
	end
	setTarget(aim, nil)
	aims[player] = nil
	for _, link in aim.links do
		link:Disconnect()
	end
	aim.character:SetAttribute("FlintAim", nil)
	reasonsOf(aim.character).aim = nil
	applySlow(aim.character)
end

local function raise(player: Player, character: Model, humanoid: Humanoid)
	lower(player)
	if os.clock() < (readyAt[player] or 0) - C.jitter then
		return
	end
	local aim: Aim = { character = character, humanoid = humanoid, since = os.clock(), target = nil, targetSince = nil, seenAt = 0, links = {} }
	aims[player] = aim
	local health = humanoid.Health
	table.insert(aim.links, humanoid.HealthChanged:Connect(function(now)
		if now < health and aim.target then -- being hit spoils the aim: the ring starts again
			aim.targetSince = os.clock()
			character:SetAttribute("FlintLockAt", workspace:GetServerTimeNow() + C.lockTime)
		end
		health = now
	end))
	table.insert(aim.links, humanoid.Died:Connect(function()
		lower(player)
	end))
	table.insert(aim.links, character.ChildRemoved:Connect(function(child)
		if child:IsA("Tool") then
			lower(player)
		end
	end))
	task.delay(C.sightsAfter, function() -- a quick tap never slows the shooter
		if aims[player] == aim then
			character:SetAttribute("FlintAim", true)
			reasonsOf(character).aim = C.aimWalk
			applySlow(character)
		end
	end)
end

local function rootOf(model: Model): BasePart?
	return model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- The client chooses the target; this keeps it honest. The ring only counts while the target can be seen.
local function look(aim: Aim)
	if aim.target then
		local now = os.clock()
		if C.canSee(aim.character, aim.target, C.keepRange) then
			aim.seenAt = now
		elseif now - aim.seenAt > C.grace + C.jitter then
			aim.targetSince = now
		end
	end
end
task.spawn(function()
	while true do
		task.wait(0.1)
		for _, aim in aims do
			look(aim)
		end
	end
end)

-- Shooting ------------------------------------------------------------------------------------------
local function wound(target: Model, effect: any)
	local humanoid = target:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return
	end
	slowDown(target, effect)
	if C.hurtsPlayers or not Players:GetPlayerFromCharacter(target) then
		humanoid:TakeDamage(C.damage)
	end
end

local function fire(player: Player, character: Model, point: any)
	local aim, root = aims[player], rootOf(character)
	if not aim or aim.character ~= character or not root or typeof(point) ~= "Vector3" then
		return
	end
	local dir = Targeting.clampDirection(point - root.Position, C.maxPitch)
	local target = aim.target
	look(aim)
	local victim = target and target:FindFirstChildOfClass("Humanoid")
	local locked = target ~= nil and rootOf(target) ~= nil and victim ~= nil and victim.Health > 0
		and C.isLocked(aim.targetSince, os.clock(), C.jitter) and os.clock() - aim.seenAt <= C.shotGrace
	lower(player)
	if not dir and not locked then
		return
	end
	readyAt[player] = os.clock() + C.reload
	player:SetAttribute("FlintlockReadyAt", workspace:GetServerTimeNow() + C.reload) -- for the hotbar
	if locked and target then
		local body = rootOf(target) :: BasePart
		wound(target, C.locked)
		notify:FireAllClients("shot", character, body.Position, true, true)
		return
	end
	local _, part, at = Targeting.sweep(character, dir, { hitRadius = C.shotRadius, reach = C.range })
	local model = part and part:FindFirstAncestorOfClass("Model")
	local alive = model and model:FindFirstChildOfClass("Humanoid")
	if model and alive then
		wound(model, C.quick)
	end
	notify:FireAllClients("shot", character, at, part ~= nil, false)
end

request.OnServerEvent:Connect(function(player: Player, what: any, value: any)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if what == "Lower" then
		lower(player)
	elseif not character or not humanoid or humanoid.Health <= 0 or not holding(character) then
		return
	elseif what == "Raise" then
		raise(player, character, humanoid)
	elseif what == "Target" then
		local aim = aims[player]
		if aim and aim.character == character and os.clock() - aim.since >= C.sightsAfter - C.jitter then
			local target = if typeof(value) == "Instance" and value:IsA("Model") then value else nil
			local root, to = rootOf(character), target and rootOf(target)
			local near = root and to and target ~= character and target:FindFirstChildOfClass("Humanoid") and (to.Position - root.Position).Magnitude <= C.keepRange
			setTarget(aim, if near then target else nil)
		end
	elseif what == "Fire" then
		fire(player, character, value)
	end
end)

-- Handing it out: everyone starts with one ------------------------------------------------------------
-- The model joins here once it is in the place: ReplicatedStorage.Weapons.FlintlockTool, a Tool with a Handle.
local function newTool(): Tool
	local ready = weapons:FindFirstChild("FlintlockTool")
	local tool = if ready then ready:Clone() :: Tool else Instance.new("Tool")
	if not ready then
		tool.RequiresHandle = false
	end
	tool.Name, tool.ToolTip, tool.CanBeDropped = C.name, "Tap to shoot, hold to take aim", false
	tool:SetAttribute("Weapon", C.name)
	CollectionService:AddTag(tool, "Flintlock")
	return tool
end

local function give(player: Player)
	local backpack = player:FindFirstChildOfClass("Backpack")
	local character = player.Character
	if not backpack or backpack:FindFirstChild(C.name) or (character and holding(character)) then
		return
	end
	newTool().Parent = backpack
end

local function added(player: Player)
	player.ChildAdded:Connect(function(child)
		if child:IsA("Backpack") then -- a new body comes with an empty one
			lower(player)
			task.defer(give, player)
		end
	end)
	give(player)
end
Players.PlayerAdded:Connect(added)
Players.PlayerRemoving:Connect(function(player)
	lower(player)
	readyAt[player] = nil
end)
for _, player in Players:GetPlayers() do
	task.spawn(added, player)
end
