-- FreshScan AI — Local Dev Seed Data
-- Applied automatically after migrations by: supabase db reset

INSERT INTO public.vendors (name, address, lat, lng, trust_score, avg_freshness_score, vendor_count, total_scans)
VALUES
  ('Howrah Fish Market',     'Howrah, West Bengal',       22.5958, 88.3099, 0, 0, 0, 0),
  ('Gariahat Market',        'Gariahat, Kolkata',          22.5196, 88.3653, 0, 0, 0, 0),
  ('New Market Fish Hall',   'New Market, Kolkata',        22.5654, 88.3499, 0, 0, 0, 0),
  ('Lake Market',            'Rashbehari, Kolkata',        22.5151, 88.3469, 0, 0, 0, 0),
  ('Maniktala Bazaar',       'Maniktala, Kolkata',         22.5807, 88.3793, 0, 0, 0, 0),
  ('Shyambazar Fish Market', 'Shyambazar, Kolkata',        22.5953, 88.3720, 0, 0, 0, 0),
  ('Jorabagan Market',       'Jorabagan, Kolkata',         22.5843, 88.3594, 0, 0, 0, 0),
  ('Jadavpur Fish Market',   'Jadavpur, Kolkata',          22.4981, 88.3706, 0, 0, 0, 0)
ON CONFLICT DO NOTHING;

-- Insert DEV bypass user so local scans don't fail foreign key constraints
INSERT INTO auth.users (
  instance_id, id, aud, role, email, encrypted_password, email_confirmed_at, created_at, updated_at, raw_app_meta_data, raw_user_meta_data, is_super_admin
) VALUES (
  '00000000-0000-0000-0000-000000000000',
  '977a222c-53a1-5f37-a984-b1c98ae18bff',
  'authenticated',
  'authenticated',
  'dev@freshscan.local',
  crypt('password123', gen_salt('bf')),
  now(),
  now(),
  now(),
  '{"provider":"email","providers":["email"]}',
  '{"full_name": "Dev Tester"}',
  false
) ON CONFLICT DO NOTHING;

INSERT INTO public.profiles (id, email, full_name)
VALUES ('977a222c-53a1-5f37-a984-b1c98ae18bff', 'dev@freshscan.local', 'Dev Tester')
ON CONFLICT DO NOTHING;
