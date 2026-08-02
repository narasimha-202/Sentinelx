diff --git a/sentinelx-ai/backend/app/agents/orchestrator.py b/sentinelx-ai/backend/app/agents/orchestrator.py
index e472faa..e3f9a3b 100644
--- a/sentinelx-ai/backend/app/agents/orchestrator.py
+++ b/sentinelx-ai/backend/app/agents/orchestrator.py
@@
-from app.models.schemas import IncidentReport, GeoPoint, IncidentStatus, ExplainabilityResult
-from app.agents.risk_agent import run_risk_prediction
+from app.models.schemas import (
+    IncidentReport,
+    GeoPoint,
+    IncidentStatus,
+    ExplainabilityResult,
+)
+from app.agents.risk_agent import run_risk_prediction
+from app.agents.resource_agent import run_resource_allocation
@@
-        # Start risk prediction (depends on detection+severity) — run concurrently with rescue/services
-        risk_task = run_risk_prediction(detection, severity, lat, lng, datetime.utcnow().isoformat())
+        # Start risk prediction and resource allocation (both depend on detection+severity)
+        # Run them concurrently with rescue/services to reduce end-to-end latency.
+        risk_task = run_risk_prediction(detection, severity, lat, lng, datetime.utcnow().isoformat())
+        resource_task = run_resource_allocation(detection, severity, lat, lng)
@@
-        # Await risk prediction with a short timeout so pipeline remains responsive
-        risk_prediction = None
-        try:
-            risk_prediction = await asyncio.wait_for(risk_task, timeout=10)
-        except asyncio.TimeoutError:
-            logger.warning("Risk prediction timed out; proceeding without it")
-        except Exception:
-            logger.exception("Risk prediction failed; proceeding without it")
+        # Await risk prediction and resource allocation with short timeouts so pipeline remains responsive
+        risk_prediction = None
+        resource_allocation = None
+        try:
+            risk_prediction = await asyncio.wait_for(risk_task, timeout=10)
+        except asyncio.TimeoutError:
+            logger.warning("Risk prediction timed out; proceeding without it")
+        except Exception:
+            logger.exception("Risk prediction failed; proceeding without it")
+
+        try:
+            resource_allocation = await asyncio.wait_for(resource_task, timeout=8)
+        except asyncio.TimeoutError:
+            logger.warning("Resource allocation timed out; proceeding without it")
+        except Exception:
+            logger.exception("Resource allocation failed; proceeding without it")
@@
-        report = IncidentReport(
+        report = IncidentReport(
             incident_id=incident_id,
             detection=detection,
             severity=severity,
             rescue_plan=rescue,
             nearby_services=services,
             guidance=guidance,
             location=GeoPoint(lat=lat, lng=lng) if lat is not None and lng is not None else None,
             address=address,
             reporter_note=reporter_note,
             created_at=datetime.utcnow(),
             status=IncidentStatus.ANALYZED,
-            risk_prediction=risk_prediction,
+            risk_prediction=risk_prediction,
+            resource_allocation=resource_allocation,
         )
