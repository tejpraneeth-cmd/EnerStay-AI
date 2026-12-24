export interface ApplianceData {
  appliance_id: string;
  name: string;
  appliance_type: "AC" | "FAN" | "LIGHTING";
  supply_type: "AC" | "DC";
  nominal_voltage_v: number;
  rated_current_a: number;
  rated_power_w: number;
  rated_power_factor: number | null;
  overvoltage_v: number;
  undervoltage_v: number;
  overcurrent_a: number;
  excessive_power_w: number;
  is_essential: boolean;
  is_enabled: boolean;
  has_measurement: boolean;
  requested_state: boolean;
  voltage_v: number | null;
  current_a: number | null;
  power_factor: number | null;
  real_power_w: number | null;
  energy_kwh: number;
  cost_inr: number;
  anomaly_status: string;
  automation_status: string;
  pre_protection_voltage_v: number | null;
  pre_protection_current_a: number | null;
  pre_protection_power_w: number | null;
}

export interface RoomData {
  room_id: string;
  room_name: string;
  room_type: "GUEST_ROOM" | "CONFERENCE_ROOM" | "RECEPTION" | string;
  is_occupied: boolean;
  current_power_w: number;
  interval_energy_kwh: number;
  cumulative_energy_kwh: number;
  estimated_cost_inr: number;
  active_appliances: number;
  total_appliances: number;
  electrical_fault_count: number;
  ml_anomaly_count: number;
  wastage_flag: boolean;
  manual_override: boolean;
  stay_status?: "CHECKED_IN" | "CHECKED_OUT";
  synthetic_stay_ref?: string;
  physical_status?: "OCCUPIED" | "VACANT" | "UNCERTAIN";
  rfid_card_status?: "INSERTED" | "REMOVED";
  door_status?: "CLOSED" | "OPEN";
  presence_status?: "DETECTED" | "CLEAR" | "STALE" | "UNAVAILABLE";
  operational_mode?: "NORMAL" | "HOUSEKEEPING" | "MAINTENANCE";
  occupancy_uncertainty_reason?: string | null;
  appliances: ApplianceData[];
}

export interface TelemetryPoint {
  timestamp: string;
  room_id: string;
  appliance_id: string;
  supply_type: string;
  voltage_v: number;
  current_a: number;
  real_power_w: number;
  pre_protection_voltage_v: number;
  pre_protection_current_a: number;
  pre_protection_power_w: number;
  anomaly_status: string;
  automation_status: string;
}

export interface AlertItem {
  timestamp: string;
  room_id: string;
  appliance_id: string;
  alert_type: string;
  voltage_v: number;
  current_a: number;
  real_power_w: number;
  message: string;
  active: boolean;
}

export interface EventItem {
  timestamp: string;
  room_id: string;
  appliance_id: string;
  previous_state: boolean;
  new_state: boolean;
  reason: string;
  priority: number;
  category: "DETERMINISTIC_PROTECTION" | "RULE_BASED_OCCUPANCY";
}

export interface RecommendationItem {
  timestamp: string;
  room_id: string;
  appliance_id: string;
  source_type: "ML_FORECAST" | "ML_ANOMALY" | "DETERMINISTIC_ALERT" | "RULE_BASED";
  reason: string;
  supporting_data: string;
  suggested_action: string;
  restrictions: string;
}

export interface SavingsComparison {
  baseline_energy_kwh: number;
  managed_energy_kwh: number;
  energy_avoided_kwh: number;
  baseline_cost_inr: number;
  managed_cost_inr: number;
  cost_avoided_inr: number;
  percentage_reduction: number;
}

export interface MonthlyProjection {
  num_rooms: number;
  avoided_power_w_per_room: number;
  hours_per_day: number;
  days_per_month: number;
  tariff_inr_per_kwh: number;
  daily_energy_avoided_kwh: number;
  monthly_energy_avoided_kwh: number;
  monthly_cost_avoided_inr: number;
}

export interface MLDetails {
  model_name: string;
  model_version: string;
  dataset_version: string;
  trained_total_rooms: number;
  trained_interval_s: number;
  horizon_steps: number;
  validation_metrics: Array<{
    model_name: string;
    mae_kwh: number;
    rmse_kwh: number;
    r2: number;
    vs_persistence_mae_pct: number;
    train_time_s: number;
    predict_time_s: number;
  }>;
  test_metrics: {
    model_name: string;
    mae_kwh: number;
    rmse_kwh: number;
    r2: number;
    vs_persistence_mae_pct: number;
  };
  appliance_anomaly_metrics: {
    detector_name?: string;
    precision: number;
    recall: number;
    f1_score: number;
    tp: number;
    fp: number;
    tn: number;
    fn: number;
    false_positive_rate: number;
    false_negative_rate: number;
    mean_detection_delay_steps?: number;
  };
  prediction_history: Array<{
    timestamp: string;
    step: number;
    predicted_next_1h_kwh: number;
    ml_anomaly: boolean;
  }>;
  appliance_anomalies: Array<{
    timestamp: string;
    room_id: string;
    appliance_id: string;
    appliance_type: string;
    power_w: number;
    normalized_residual: number;
  }>;
}

export interface HotelStateSnapshot {
  runtime: {
    status: "IDLE" | "RUNNING" | "PAUSED" | "STOPPED";
    mode: string;
    sim_clock: string;
    step_count: number;
    complete_record_count: number;
    is_simulated: boolean;
    config: {
      hotel_name: string;
      use_default_hotel: boolean;
      num_guest_rooms: number;
      sampling_interval_seconds: number;
      simulation_speed: number;
      tariff_inr_per_kwh: number;
      enable_automation: boolean;
      vacancy_delay_seconds: number;
      recovery_delay_seconds: number;
      min_ac_restart_seconds: number;
    };
  };
  overview: {
    total_power_kw: number;
    ac_power_kw: number;
    dc_power_kw: number;
    peak_demand_kw: number;
    average_demand_kw: number;
    total_energy_kwh: number;
    estimated_cost_inr: number;
    occupied_rooms: number;
    vacant_rooms: number;
    total_rooms: number;
    active_appliances: number;
    total_appliances: number;
    active_faults: number;
    ml_anomalies_count: number;
    automation_actions_count: number;
    next_1h_forecast_kwh: number | null;
    forecast_status: string;
    forecast_compatible: boolean;
    compatibility_message: string;
    model_name: string | null;
  };
  rooms: RoomData[];
  power_series: Array<{
    timestamp: string;
    power_kw: number;
    energy_kwh: number;
    occupied_rooms: number;
  }>;
  telemetry_history: TelemetryPoint[];
  appliance_breakdown: Array<{
    category: string;
    energy_kwh: number;
  }>;
  analytics: {
    ac_kwh: number;
    dc_kwh: number;
    occupied_kwh: number;
    vacant_kwh: number;
  };
  alerts: AlertItem[];
  events: EventItem[];
  recommendations: RecommendationItem[];
  savings: {
    comparison: SavingsComparison;
    automation_action_count: number;
    room_rows: Array<{
      room_id: string;
      baseline_kwh: number;
      managed_kwh: number;
      avoided_kwh: number;
      cost_avoided_inr: number;
    }>;
    appliance_rows: Array<{
      room_id: string;
      appliance_id: string;
      baseline_kwh: number;
      managed_kwh: number;
      avoided_kwh: number;
      cost_avoided_inr: number;
    }>;
  } | null;
  ml_details: MLDetails | null;
  predefined_scenarios: string[];
}
