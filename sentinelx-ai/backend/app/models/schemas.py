from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DisasterType(str, Enum):
    FLOOD = "flood"
    FIRE = "fire"
    EARTHQUAKE = "earthquake"
    ACCIDENT = "accident"
    LANDSLIDE = "landslide"
    STORM = "storm"
    BUILDING_COLLAPSE = "building_collapse"
    UNKNOWN = "unknown"


class SeverityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    NEW = "new"
    ANALYZING = "analyzing"
    ANALYZED = "analyzed"
    DISPATCHED = "dispatched"
    RESOLVED = "resolved"
    FAILED = "failed"


class GeoPoint(BaseModel):
    lat: float
    lng: float


class EvidenceItem(BaseModel):
    # A piece of evidence the vision model used to support its decision.
    label: Optional[str] = None
    score: Optional[float] = None
    source: Optional[str] = None  # e.g. "vision_model", "text_prompt"
    snippet: Optional[str] = None  # short textual justification
    image_region: Optional[Dict[str, int]] = None  # bbox: {x,y,w,h}


class DetectedObject(BaseModel):
    label: str
    confidence: float = Field(ge=0, le=1)
    bbox: Optional[Dict[str, int]] = None  # {x,y,w,h}


class DetectedVisualFeature(BaseModel):
    # A higher-level visual feature (e.g. "waterline on building facade")
    name: str
    description: Optional[str] = None
    confidence: Optional[float] = Field(ge=0, le=1)
    image_region: Optional[Dict[str, int]] = None


class AlternativeProbability(BaseModel):
    disaster_type: DisasterType
    probability: float = Field(ge=0, le=1)


class ExplainabilityResult(BaseModel):
    evidence: List[EvidenceItem] = Field(default_factory=list)
    confidence_breakdown: Dict[str, float] = Field(default_factory=dict)
    detected_visual_features: List[DetectedVisualFeature] = Field(default_factory=list)
    reasoning: Optional[str] = None


class DetectionResult(BaseModel):
    # Keep original fields for backward compatibility
    disaster_type: DisasterType
    confidence: float = Field(ge=0, le=1)
    description: str
    visible_hazards: List[str] = Field(default_factory=list)
    affected_area_estimate: Optional[str] = None

    # New explainability fields
    evidence: List[EvidenceItem] = Field(default_factory=list)
    detected_objects: List[DetectedObject] = Field(default_factory=list)
    reasoning: Optional[str] = None
    confidence_breakdown: Dict[str, float] = Field(default_factory=dict)
    alternative_disaster_probabilities: List[AlternativeProbability] = Field(default_factory=list)

    # New: higher-level detected visual features for UI cards
    detected_visual_features: List[DetectedVisualFeature] = Field(default_factory=list)

    # --- Phase 1 additional optional observation fields ---
    # New optional structured fields for richer UI and downstream agents
    disaster_category: Optional[str] = None           # e.g., "hydrological", "meteorological", "structural"
    location_type: Optional[str] = None               # e.g., "urban", "rural", "coastal", "bridge", "road"

    flood_depth_estimate_m: Optional[float] = None    # meters
    fire_intensity: Optional[float] = Field(default=None, ge=0, le=100)  # relative 0-100
    smoke_density: Optional[float] = Field(default=None, ge=0, le=100)   # relative 0-100
    water_velocity_m_s: Optional[float] = None        # meters/second
    road_blockage_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    visibility_m: Optional[float] = None

    estimated_buildings_affected: Optional[int] = None
    estimated_vehicles_affected: Optional[int] = None
    estimated_people: Optional[int] = None
    estimated_children: Optional[int] = None
    estimated_elderly: Optional[int] = None
    estimated_animals: Optional[int] = None

    estimated_economic_loss: Optional[float] = None   # currency estimate


class SeverityResult(BaseModel):
    score: int = Field(ge=0, le=100)
    level: SeverityLevel
    reasoning: str
    estimated_people_at_risk: Optional[str] = None
    infrastructure_damage: Optional[str] = None

    # New structured metrics (optional)
    human_risk: Optional[int] = Field(default=None, ge=0, le=100)
    infrastructure_risk: Optional[int] = Field(default=None, ge=0, le=100)
    medical_risk: Optional[int] = Field(default=None, ge=0, le=100)
    transport_risk: Optional[int] = Field(default=None, ge=0, le=100)
    economic_loss_estimate: Optional[float] = None  # currency/estimate
    electric_hazard_risk: Optional[int] = Field(default=None, ge=0, le=100)
    overall_severity_score: Optional[int] = Field(default=None, ge=0, le=100)


class RiskForecast(BaseModel):
    horizon_hours: int
    probability_increase: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    expected_severity: Optional[int] = Field(default=None, ge=0, le=100)
    expected_people_at_risk_change: Optional[str] = None
    key_drivers: List[str] = Field(default_factory=list)
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class RiskPrediction(BaseModel):
    overall_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    short_term: List[RiskForecast] = Field(default_factory=list)
    medium_term: List[RiskForecast] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    provenance: Optional[Dict[str, str]] = None


class RescueAction(BaseModel):
    priority: int
    action: str
    responsible_party: str  # e.g. "Fire Dept", "Medical", "Civil Defense"
    timeframe: str  # e.g. "Immediate", "Within 1 hour"


class RescuePlan(BaseModel):
    actions: List[RescueAction]
    resources_needed: List[str]
    evacuation_recommended: bool
    evacuation_notes: Optional[str] = None


class NearbyService(BaseModel):
    name: str
    type: str  # hospital, shelter, fire_station, police
    address: str
    location: GeoPoint
    distance_km: Optional[float] = None
    phone: Optional[str] = None


class MultilingualGuidance(BaseModel):
    language_code: str
    language_name: str
    instructions: str


class IncidentReport(BaseModel):
    incident_id: str
    detection: DetectionResult
    severity: SeverityResult
    rescue_plan: RescuePlan
    nearby_services: List[NearbyService]
    guidance: List[MultilingualGuidance]
    location: Optional[GeoPoint] = None
    address: Optional[str] = None
    reporter_note: Optional[str] = None
    created_at: datetime
    status: IncidentStatus
    pdf_url: Optional[str] = None

    # Optional aggregated explainability payload produced by a dedicated explainability agent
    explainability: Optional[ExplainabilityResult] = None

    # Optional aggregated risk prediction produced by the RiskPrediction agent
    risk_prediction: Optional[RiskPrediction] = None


class IncidentSummary(BaseModel):
    incident_id: str
    disaster_type: DisasterType
    severity_level: SeverityLevel
    status: IncidentStatus
    created_at: datetime
    location: Optional[GeoPoint] = None
    address: Optional[str] = None


class AnalyzeRequest(BaseModel):
    reporter_note: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    address: Optional[str] = None
    languages: List[str] = ["en"]


class IncidentStatusResponse(BaseModel):
    incident_id: str
    status: IncidentStatus
    error: Optional[str] = None


class DashboardStats(BaseModel):
    total_incidents: int
    by_severity: Dict[str, int]
    by_type: Dict[str, int]
    by_status: Dict[str, int]
    recent: List[IncidentSummary]
