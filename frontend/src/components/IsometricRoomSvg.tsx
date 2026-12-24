import type { ApplianceData, RoomData } from "../types/simulation";

interface IsometricRoomSvgProps {
  room: RoomData;
  selectedApplianceId: string | null;
  onSelectAppliance: (applianceId: string) => void;
}

function getStatusColor(app: ApplianceData): string {
  const isFault =
    app.anomaly_status !== "NORMAL" &&
    app.anomaly_status !== "AWAITING_STEP" &&
    !app.anomaly_status.includes("NORMAL");
  if (isFault) return "#DC5050";
  if (!app.is_enabled) return "#9298A3";
  return "#31966D";
}

function formatPower(app: ApplianceData | undefined): string {
  if (!app) return "—";
  if (!app.has_measurement) return `Rated ${app.rated_power_w.toFixed(0)} W`;
  return `${(app.real_power_w ?? 0).toFixed(0)} W`;
}

function isConsuming(app: ApplianceData | undefined): boolean {
  return Boolean(app && app.has_measurement && app.is_enabled && (app.real_power_w ?? 0) > 0);
}

export function IsometricRoomSvg({
  room,
  selectedApplianceId,
  onSelectAppliance,
}: IsometricRoomSvgProps) {
  const ac = room.appliances.find((a) => a.appliance_type === "AC");
  const fan = room.appliances.find((a) => a.appliance_type === "FAN");
  const light = room.appliances.find((a) => a.appliance_type === "LIGHTING");

  const acColor = ac ? getStatusColor(ac) : "#9298A3";
  const fanColor = fan ? getStatusColor(fan) : "#9298A3";
  const lightColor = light ? getStatusColor(light) : "#9298A3";

  const isConference = room.room_type === "CONFERENCE_ROOM";
  const isReception = room.room_type === "RECEPTION";

  return (
    <div className="relative w-full flex flex-col items-center">
      <svg
        viewBox="0 0 560 360"
        className="w-full max-w-[560px] h-auto select-none"
        role="img"
        aria-label={`Architectural isometric cutaway of ${room.room_name}`}
      >
        <defs>
          <linearGradient id="wallL" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FCFBF7" />
            <stop offset="100%" stopColor="#EAE6DA" />
          </linearGradient>
          <linearGradient id="wallR" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor="#F0EDE4" />
          </linearGradient>
          <linearGradient id="floorBase" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#F9F7F0" />
            <stop offset="100%" stopColor="#E6E1D3" />
          </linearGradient>
          <radialGradient id="lampGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="rgba(242, 172, 25, 0.45)" />
            <stop offset="100%" stopColor="rgba(242, 172, 25, 0)" />
          </radialGradient>
        </defs>

        {/* Isometric Floor Slab */}
        <polygon
          points="280,175 495,258 280,340 65,258"
          fill="url(#floorBase)"
          stroke="#D3CEC0"
          strokeWidth="1.5"
        />
        {/* Floor Grid / Wood Plank Lines */}
        <line x1="172" y1="216" x2="388" y2="299" stroke="#DFDBD0" strokeWidth="0.8" />
        <line x1="120" y1="237" x2="335" y2="319" stroke="#DFDBD0" strokeWidth="0.8" />
        <line x1="226" y1="196" x2="442" y2="279" stroke="#DFDBD0" strokeWidth="0.8" />

        {/* Left Architectural Wall */}
        <polygon
          points="65,115 280,32 280,175 65,258"
          fill="url(#wallL)"
          stroke="#D3CEC0"
          strokeWidth="1.5"
        />
        {/* Right Architectural Wall */}
        <polygon
          points="280,32 495,115 495,258 280,175"
          fill="url(#wallR)"
          stroke="#D3CEC0"
          strokeWidth="1.5"
        />

        {/* Window with Curtains on Left Wall */}
        <g>
          <polygon
            points="95,142 162,116 162,175 95,201"
            fill="#E7F1F6"
            stroke="#C7C1B2"
            strokeWidth="1.5"
          />
          <line x1="128" y1="129" x2="128" y2="188" stroke="#C7C1B2" strokeWidth="1" />
          {/* Curtains */}
          <polygon points="95,142 108,137 108,196 95,201" fill="#E3DDD0" opacity="0.85" />
          <polygon points="150,121 162,116 162,175 150,180" fill="#E3DDD0" opacity="0.85" />
        </g>

        {/* Door Frame on Right Wall */}
        <g>
          <polygon
            points="430,136 472,152 472,248 430,232"
            fill="#E9E4D8"
            stroke="#C7C1B2"
            strokeWidth="1.4"
          />
          <circle cx="437" cy="192" r="2.2" fill="#9298A3" />
        </g>

        {/* Room-Type Specific Furniture */}
        {isConference ? (
          /* Conference Table + Chairs + Presentation Screen */
          <g>
            <polygon points="315,78 405,112 405,152 315,118" fill="#262626" stroke="#D3CEC0" strokeWidth="1.5" />
            <polygon points="220,232 340,210 385,232 265,254" fill="#FFFFFF" stroke="#C7C1B2" strokeWidth="1.5" />
            <polygon points="220,232 265,254 265,264 220,242" fill="#DDD8CA" />
            <polygon points="265,254 385,232 385,242 265,264" fill="#CFC9BA" />
            {/* Chairs */}
            <circle cx="245" cy="215" r="8" fill="#EEECE5" stroke="#C7C1B2" />
            <circle cx="295" cy="204" r="8" fill="#EEECE5" stroke="#C7C1B2" />
            <circle cx="320" cy="264" r="8" fill="#EEECE5" stroke="#C7C1B2" />
            <circle cx="365" cy="252" r="8" fill="#EEECE5" stroke="#C7C1B2" />
          </g>
        ) : isReception ? (
          /* Reception Counter + Monitor + Lobby Sofa */
          <g>
            <polygon points="205,218 320,175 350,187 235,230" fill="#FFFFFF" stroke="#C7C1B2" strokeWidth="1.5" />
            <polygon points="205,218 235,230 235,262 205,250" fill="#E4DFD2" />
            <polygon points="235,230 350,187 350,219 235,262" fill="#D5CFC0" />
            {/* Desk Monitor */}
            <polygon points="265,188 292,178 292,198 265,208" fill="#262626" />
            {/* Lobby Bench */}
            <polygon points="335,245 405,272 375,286 305,259" fill="#E8F5ED" stroke="#31966D" strokeWidth="1.2" />
          </g>
        ) : (
          /* Guest Room: Hotel Bed + Headboard + Duvet + Pillows + Bedside Tables */
          <g opacity={room.is_occupied ? 1 : 0.78}>
            {/* Headboard */}
            <polygon points="300,158 398,196 398,225 300,187" fill="#D8D2C5" stroke="#C2BCAD" strokeWidth="1.2" />
            {/* Bedside Table Left */}
            <polygon points="258,182 288,194 274,202 244,190" fill="#FFFFFF" stroke="#CFC9BA" />
            <polygon points="244,190 274,202 274,222 244,210" fill="#E3DFD3" />
            {/* Mattress & Bedding */}
            <polygon points="292,188 396,228 326,264 222,224" fill="#FFFFFF" stroke="#CFC9BA" strokeWidth="1.4" />
            {/* Duvet Blanket */}
            <polygon points="268,205 372,245 326,264 222,224" fill={room.is_occupied ? "#E8F5ED" : "#F0EDE4"} stroke="#D3CEC0" />
            {/* Bed Base */}
            <polygon points="222,224 326,264 326,282 222,242" fill="#DDD8CA" stroke="#C7C1B2" />
            <polygon points="326,264 396,228 396,246 326,282" fill="#CFC9BA" stroke="#C2BCAD" />
            {/* Pillows */}
            <polygon points="296,192 326,204 312,213 282,201" fill="#FFFFFF" stroke="#CFC9BA" />
            <polygon points="338,208 368,220 354,229 324,217" fill="#FFFFFF" stroke="#CFC9BA" />
          </g>
        )}

        {/* Distribution Box (DB-BUS) */}
        <g transform="translate(264, 122)">
          <rect x="0" y="0" width="32" height="38" rx="6" fill="#FFFFFF" stroke="#F2AC19" strokeWidth="2" />
          <text x="16" y="16" textAnchor="middle" fontSize="8" fontWeight="700" fill="#737373">DB</text>
          <text x="16" y="28" textAnchor="middle" fontSize="9" fontWeight="800" fill="#262626">BUS</text>
        </g>

        {/* Animated Energy Flow Paths (only active when consuming power) */}
        {ac && (
          <path
            d="M264,138 L206,116"
            fill="none"
            stroke={isConsuming(ac) ? "#F2AC19" : "#D8D3C6"}
            strokeWidth="2.4"
            className={isConsuming(ac) ? "energy-flow-line" : ""}
          />
        )}
        {fan && (
          <path
            d="M280,122 L280,68"
            fill="none"
            stroke={isConsuming(fan) ? "#F2AC19" : "#D8D3C6"}
            strokeWidth="2.4"
            className={isConsuming(fan) ? "energy-flow-line" : ""}
          />
        )}
        {light && (
          <path
            d="M296,138 L398,158"
            fill="none"
            stroke={isConsuming(light) ? "#F2AC19" : "#D8D3C6"}
            strokeWidth="2.4"
            className={isConsuming(light) ? "energy-flow-line" : ""}
          />
        )}

        {/* Hotspot 1: Split AC Unit (Left Wall) */}
        {ac && (
          <g onClick={() => onSelectAppliance(ac.appliance_id)} className="cursor-pointer">
            <polygon
              points="166,104 232,78 232,102 166,128"
              fill={selectedApplianceId === ac.appliance_id ? "#FFF8E6" : "#FFFFFF"}
              stroke={acColor}
              strokeWidth={selectedApplianceId === ac.appliance_id ? "2.6" : "2"}
            />
            <line x1="174" y1="118" x2="224" y2="98" stroke={acColor} strokeWidth="1.2" />
            <circle cx="199" cy="68" r="13" fill="#FFFFFF" stroke={acColor} strokeWidth="2" />
            <text x="199" y="72" textAnchor="middle" fontSize="9.5" fontWeight="800" fill={acColor}>
              AC
            </text>
            <text x="199" y="142" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#262626">
              {formatPower(ac)}
            </text>
          </g>
        )}

        {/* Hotspot 2: Ceiling Fan (Top Center) */}
        {fan && (
          <g onClick={() => onSelectAppliance(fan.appliance_id)} className="cursor-pointer">
            <g transform="translate(280, 56)">
              <line x1="-26" y1="0" x2="26" y2="0" stroke={fanColor} strokeWidth="3.2" strokeLinecap="round" />
              <line x1="-12" y1="-10" x2="12" y2="10" stroke={fanColor} strokeWidth="2.6" strokeLinecap="round" />
              <circle cx="0" cy="0" r="6" fill="#FFFFFF" stroke={fanColor} strokeWidth="2.2" />
            </g>
            <rect
              x="244"
              y="22"
              width="72"
              height="18"
              rx="9"
              fill={selectedApplianceId === fan.appliance_id ? "#FFF8E6" : "#FFFFFF"}
              stroke={fanColor}
              strokeWidth="1.5"
            />
            <text x="280" y="34" textAnchor="middle" fontSize="9" fontWeight="700" fill={fanColor}>
              FAN · {formatPower(fan)}
            </text>
          </g>
        )}

        {/* Hotspot 3: LED Lighting Fixture (Right Wall) */}
        {light && (
          <g onClick={() => onSelectAppliance(light.appliance_id)} className="cursor-pointer">
            {isConsuming(light) && <circle cx="406" cy="158" r="32" fill="url(#lampGlow)" />}
            <circle
              cx="406"
              cy="158"
              r="18"
              fill={isConsuming(light) ? "#FFF6D6" : "#F5F3ED"}
              stroke={lightColor}
              strokeWidth={selectedApplianceId === light.appliance_id ? "2.8" : "2"}
            />
            <text x="406" y="162" textAnchor="middle" fontSize="9.5" fontWeight="800" fill={lightColor}>
              LED
            </text>
            <text x="406" y="189" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#262626">
              {formatPower(light)} ({light.supply_type})
            </text>
          </g>
        )}
      </svg>
      <p className="text-[11px] text-[#737373] mt-0.5 text-center">
        Simplified architectural cutaway ({room.room_type.replace("_", " ")}) — click AC, Fan, or LED to inspect
      </p>
    </div>
  );
}
