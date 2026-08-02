--- a/sentinelx-ai/backend/app/agents/orchestrator.py
+++ b/sentinelx-ai/backend/app/agents/orchestrator.py
@@
-from app.services.pdf_service import generate_incident_pdf
+try:
+    # Prefer the QR/cover wrapper when available
+    from app.services.pdf_qr_wrapper import generate_incident_pdf
+except Exception:
+    from app.services.pdf_service import generate_incident_pdf
@@
-        # Generate PDF report
-        pdf_path = generate_incident_pdf(report)
+        # Generate PDF report (using QR/cover wrapper when available)
+        try:
+            pdf_path = generate_incident_pdf(report)
+        except Exception:
+            # As a last resort call the base generator
+            from app.services.pdf_service import generate_incident_pdf as _base_gen
+            pdf_path = _base_gen(report)
         pdf_url = fb.upload_file(pdf_path, f"reports/{incident_id}.pdf")
         report.pdf_url = pdf_url
