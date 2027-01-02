-- Issue #188: record where a scan's scores came from.
-- 'server'    = predicted by the backend
-- 'edge_onnx' = reported by the browser and not verified by the server
ALTER TABLE public.scans
    ADD COLUMN IF NOT EXISTS inference_source TEXT NOT NULL DEFAULT 'server';
