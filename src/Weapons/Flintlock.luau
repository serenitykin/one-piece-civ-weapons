--!strict
-- The flintlock's numbers and rules, shared by server and clients. First guesses for playtesting.
-- Its job is to catch people who run: a small wound and a slow, never a way to win a fight alone.
-- Tap = a fast shot at the mouse. Hold = sights: a ring closes on a target, and once closed the shot cannot miss.
local Flintlock = {
	name = "Flintlock",
	damage = 5, -- the first punch does 12
	reload = 2.6,
	range = 140, -- studs, a shot at the mouse
	shotRadius = 0.7, -- how forgiving that shot is
	maxPitch = math.rad(80),

	sightsAfter = 0.22, -- held longer than this, the sights come up
	lockTime = 2.65, -- how long the ring takes to close (was 1.15; owner: hold 1 to 2 seconds longer)
	lockRange = 75,
	keepRange = 95, -- once caught, a runner has to get this far away
	grace = 0.8, -- seconds behind cover before the ring is lost
	shotGrace = 0.35, -- a closed ring still hits somebody who slipped behind cover this recently
	-- The ring takes whoever is nearest to the mouse, anywhere on screen, and then holds on by itself.
	-- To choose somebody else, move the mouse onto them: this close (1080-pixel-high screen), this long.
	pick = 70,
	switch = 0.12,
	aimWalk = 0.45, -- walking speed with the sights up: the price of the sure shot
	warning = 0.4, -- the shooter blinks red this long before the ring closes

	-- A clean tap is worth more than a sure shot.
	quick = { slow = 0.5, seconds = 2.6 },
	locked = { slow = 0.62, seconds = 1.8 },
	-- Several gunmen must not hold someone for ever.
	longest = 4.5, -- seconds slowed without a break
	rest = 2, -- then nobody can slow them for this long

	-- Existing game rule: players are not hurt by each other until the fighting rules are decided.
	-- Slowing them is this weapon's whole purpose, so that already works.
	hurtsPlayers = false,

	jitter = 0.15, -- allowance for network timing

	shoulder = Vector3.new(2.2, 0.4, 0), -- camera with the sights up, or the arm hides gun and target
	-- Moving parts, in degrees round their pins: at rest, and when the shot goes off.
	turns = { Hammer = { -34, 24 }, Frizzen = { 0, 62 }, Trigger = { 0, 16 } },
}

-- Can this shooter see that body? Its middle or its head is enough, so jumping and low walls do not hide it.
function Flintlock.canSee(character: Model, target: Model?, range: number): boolean
	local from = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local to = target and target:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = target and target:FindFirstChildOfClass("Humanoid")
	if not from or not to or not target or target == character or not humanoid or humanoid.Health <= 0 or not target:IsDescendantOf(workspace) then
		return false
	end
	local eye = from.Position + Vector3.new(0, 1.5, 0)
	if (to.Position - eye).Magnitude > range then
		return false
	end
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character, target }
	params.RespectCanCollide = true
	params.IgnoreWater = true
	for _, up in { 0, 1.5 } do
		if not workspace:Raycast(eye, to.Position + Vector3.new(0, up, 0) - eye, params) then
			return true
		end
	end
	return false
end

export type Slow = { from: number, till: number, scale: number }

-- 0 = the ring has just appeared, 1 = closed.
function Flintlock.share(since: number, now: number): number
	return math.clamp((now - since) / Flintlock.lockTime, 0, 1)
end

-- How large the closing ring is drawn, 1 = exactly on the target.
function Flintlock.ringScale(share: number): number
	return 1 + 2.4 * (1 - share)
end

function Flintlock.isLocked(since: number?, now: number, allowance: number): boolean
	return since ~= nil and now - since >= Flintlock.lockTime - allowance
end

-- The slow after one more hit. nil = no effect, because the victim is still resting from the last one.
-- Hits do not add up: the stronger slow and the later end count, up to the longest allowed.
function Flintlock.addSlow(old: Slow?, now: number, scale: number, seconds: number): Slow?
	if not old or now >= old.till + Flintlock.rest then
		return { from = now, till = now + seconds, scale = scale }
	elseif now >= old.till then
		-- A break shorter than the rest only counts as one if they had not been held for the full time.
		if old.till - old.from >= Flintlock.longest - 1e-3 then
			return nil
		end
		return { from = now - (old.till - old.from), till = math.min(now + seconds, now - (old.till - old.from) + Flintlock.longest), scale = scale }
	end
	return { from = old.from, till = math.max(old.till, math.min(now + seconds, old.from + Flintlock.longest)), scale = math.min(old.scale, scale) }
end

return Flintlock
