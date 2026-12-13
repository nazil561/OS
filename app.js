// app.js v17 — COMPLETE. Onboarding + body.glb realistic model + med→organ highlighting + full dashboard
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const $ = (id) => document.getElementById(id);
const STORAGE_KEY = 'healthmemory_patients_v17';

// ============================================================
// PURPOSE → ORGANS MAPPING
// ============================================================
const PURPOSE_TARGETS = {
  diabetes:    { targets:['pancreas','liver'],  impact:'Glucose regulation' },
  bp:          { targets:['heart'],             impact:'Blood pressure' },
  cholesterol: { targets:['liver'],             impact:'Cholesterol' },
  bones:       { targets:['skeleton'],          impact:'Bone density' },
  lungs:       { targets:['lungs'],             impact:'Breathing' },
  pain:        { targets:['muscles'],           impact:'Pain relief' },
  brain:       { targets:['brain'],             impact:'Neurological' },
  heart:       { targets:['heart'],             impact:'Cardiac' },
  kidneys:     { targets:['kidneys'],           impact:'Renal' },
  stomach:     { targets:['stomach'],           impact:'Digestive' }
};

// ============================================================
// DEFAULT PATIENTS (fallback)
// ============================================================
const DEFAULT_PATIENTS = {
  p1: {
    id:'HM-001', name:'Ammi', relation:'Mother', age:58,
    phone:'+91 98765 43210', status:'STABLE',
    tags:['Type 2 Diabetes','Hypertension'],
    meds:[
      {name:'Metformin',dose:'500mg',time:'08:00',status:'taken',impact:'Glucose regulation',targets:['pancreas','liver']},
      {name:'Amlodipine',dose:'5mg',time:'09:00',status:'taken',impact:'Blood pressure',targets:['heart']},
      {name:'Atorvastatin',dose:'10mg',time:'21:00',status:'upcoming',impact:'Cholesterol',targets:['liver']},
      {name:'Vitamin D3',dose:'1000IU',time:'13:00',status:'missed',impact:'Bone density',targets:['skeleton']}
    ],
    organs:{brain:{val:91,state:'STEADY'},heart:{val:78,state:'IMPROVING'},lungs:{val:96,state:'STEADY'}},
    adherence:{score:85,days:[90,100,70,85,60,95,85]},
    labs:[
      {name:'Glucose (F)',unit:'mg/dL',val:128,delta:-12,good:true,spark:[156,148,144,139,132,128,130]},
      {name:'HbA1c',unit:'%',val:6.9,delta:-0.4,good:true,spark:[7.6,7.5,7.4,7.2,7.0,6.9,6.9]},
      {name:'BP Systolic',unit:'mmHg',val:138,delta:-6,good:true,spark:[148,146,144,142,140,138,138]},
      {name:'Cholesterol',unit:'mg/dL',val:212,delta:4,good:false,spark:[200,204,208,210,214,212,212]}
    ],
    records:[
      {type:'LAB',title:'Lipid panel uploaded',date:'Dec 10',meta:'Telegram photo · parsed'},
      {type:'DOSE',title:'Vitamin D3 missed',date:'Dec 09',meta:'Reminder sent'},
      {type:'LAB',title:'Fasting glucose 128 mg/dL',date:'Dec 08',meta:'Dr. Rehman'},
      {type:'DOSE',title:'Metformin taken',date:'Dec 08',meta:'Bot confirmation'},
      {type:'REPORT',title:'Monthly summary sent',date:'Dec 01',meta:'PDF to family group'}
    ],
    tg:[
      {user:'Bot',text:'Good morning. Ammi has <code>4 doses</code> today.',time:'07:02'},
      {user:'Caregiver',text:'Logged Metformin at 08:00 ✓',time:'08:04'},
      {user:'Bot',text:'⚠️ Vitamin D3 at 13:00 was not confirmed.',time:'14:00'},
      {user:'Bot',text:'New report parsed. Glucose trending ↓.',time:'16:12'}
    ]
  }
};

let PATIENTS = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null') || DEFAULT_PATIENTS;
const state = { patientId: Object.keys(PATIENTS)[0] || 'p1', focusOrgan:null };

// ============================================================
// ONBOARDING FORM
// ============================================================
function showOnboarding() {
  const overlay = document.createElement('div');
  overlay.id = 'ob-overlay';
  overlay.style.cssText = 'position:fixed;inset:0;z-index:9999;background:rgba(2,4,10,0.95);display:flex;align-items:center;justify-content:center;padding:20px;overflow-y:auto;font-family:DM Sans,system-ui,sans-serif;';
  overlay.innerHTML = `
    <div style="width:min(720px,100%);background:linear-gradient(180deg,#0A1520,#060C14);border:1px solid rgba(0,245,212,0.3);border-radius:14px;padding:32px;color:#E8F0F6;box-shadow:0 0 60px rgba(0,245,212,0.15);max-height:90vh;overflow-y:auto;">
      <h1 style="font-family:'Chakra Petch',sans-serif;font-size:26px;margin:0 0 6px;color:#00F5D4;">Welcome to HealthMemory</h1>
      <p style="font-size:13px;color:#8C9CAE;margin:0 0 24px;">Set up the person you're caring for. Data stays on your device.</p>

      <form id="ob-form">
        <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid rgba(0,245,212,0.12);">
          <h3 style="font-family:'IBM Plex Mono',monospace;font-size:11px;color:#00F5D4;letter-spacing:0.14em;text-transform:uppercase;margin:0 0 14px;">01 · Patient Basics</h3>
          <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;">
            <label style="display:flex;flex-direction:column;gap:5px;">
              <span style="font-size:11px;color:#8C9CAE;">Name</span>
              <input name="name" required minlength="2" maxlength="60" placeholder="Ammi" style="background:rgba(255,255,255,0.04);border:1px solid rgba(0,245,212,0.2);color:#E8F0F6;padding:10px 12px;border-radius:6px;font-size:13px;outline:none;">
            </label>
            <label style="display:flex;flex-direction:column;gap:5px;">
              <span style="font-size:11px;color:#8C9CAE;">Age</span>
              <input name="age" type="number" required min="0" max="120" step="1" inputmode="numeric" placeholder="58" style="background:rgba(255,255,255,0.04);border:1px solid rgba(0,245,212,0.2);color:#E8F0F6;padding:10px 12px;border-radius:6px;font-size:13px;outline:none;">
            </label>
            <label style="display:flex;flex-direction:column;gap:5px;">
              <span style="font-size:11px;color:#8C9CAE;">Relation</span>
              <select name="relation" style="background:rgba(255,255,255,0.04);border:1px solid rgba(0,245,212,0.2);color:#E8F0F6;padding:10px 12px;border-radius:6px;font-size:13px;outline:none;">
                <option>Mother</option><option>Father</option><option>Spouse</option><option>Child</option><option>Sibling</option><option>Grandparent</option><option>Other</option>
              </select>
            </label>
            <label style="display:flex;flex-direction:column;gap:5px;">
              <span style="font-size:11px;color:#8C9CAE;">Phone</span>
              <input name="phone" type="tel" required pattern="\+?[0-9][0-9 ()\-]{6,19}" maxlength="20" placeholder="+91 98765 43210" style="background:rgba(255,255,255,0.04);border:1px solid rgba(0,245,212,0.2);color:#E8F0F6;padding:10px 12px;border-radius:6px;font-size:13px;outline:none;">
            </label>
          </div>
        </section>

        <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid rgba(0,245,212,0.12);">
          <h3 style="font-family:'IBM Plex Mono',monospace;font-size:11px;color:#00F5D4;letter-spacing:0.14em;text-transform:uppercase;margin:0 0 14px;">02 · Conditions</h3>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            ${['Type 2 Diabetes','Hypertension','COPD','Arthritis','Heart Disease','Kidney Disease','Dementia','Asthma','Thyroid'].map(c =>
              `<label style="display:inline-flex;align-items:center;gap:6px;padding:8px 12px;background:rgba(0,245,212,0.06);border:1px solid rgba(0,245,212,0.2);border-radius:6px;font-size:12px;cursor:pointer;color:#B8CCDA;">
                <input type="checkbox" name="conditions" value="${c}"> ${c}
              </label>`
            ).join('')}
          </div>
        </section>

        <section style="margin-bottom:24px;">
          <h3 style="font-family:'IBM Plex Mono',monospace;font-size:11px;color:#00F5D4;letter-spacing:0.14em;text-transform:uppercase;margin:0 0 14px;">03 · Medications</h3>
          <div id="ob-meds"></div>
          <button type="button" id="ob-add-med" style="background:transparent;border:1px dashed rgba(0,245,212,0.4);color:#00F5D4;padding:9px 14px;border-radius:6px;cursor:pointer;font-family:'IBM Plex Mono',monospace;font-size:11px;letter-spacing:0.08em;margin-top:6px;">+ ADD MEDICATION</button>
        </section>

        <button type="submit" style="width:100%;margin-top:12px;padding:14px;background:linear-gradient(135deg,#00F5D4,#00B89C);color:#02040A;border:none;border-radius:8px;font-family:'Chakra Petch',sans-serif;font-size:14px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;cursor:pointer;">Continue to Dashboard →</button>
      </form>
    </div>
  `;
  document.body.appendChild(overlay);

  const medsContainer = overlay.querySelector('#ob-meds');
  const addMedRow = () => {
    const row = document.createElement('div');
    row.className = 'ob-med-row';
    row.style.cssText = 'display:grid;grid-template-columns:1.5fr 1fr 1fr 1.6fr;gap:8px;margin-bottom:8px;';
    row.innerHTML = `
      <input placeholder="Medication name" class="med-name" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.1);color:#E8F0F6;padding:9px 11px;border-radius:5px;font-size:12px;outline:none;">
      <input placeholder="Dose" class="med-dose" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.1);color:#E8F0F6;padding:9px 11px;border-radius:5px;font-size:12px;outline:none;">
      <input type="time" class="med-time" value="08:00" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.1);color:#E8F0F6;padding:9px 11px;border-radius:5px;font-size:12px;outline:none;">
      <select class="med-purpose" style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.1);color:#E8F0F6;padding:9px 11px;border-radius:5px;font-size:12px;outline:none;">
        <option value="">Purpose...</option>
        <option value="diabetes">Diabetes → Pancreas + Liver</option>
        <option value="bp">Blood Pressure → Heart</option>
        <option value="cholesterol">Cholesterol → Liver</option>
        <option value="bones">Bones → Skeleton</option>
        <option value="lungs">Lungs → Lungs</option>
        <option value="pain">Pain → Muscles</option>
        <option value="brain">Brain → Brain</option>
        <option value="heart">Cardiac → Heart</option>
        <option value="kidneys">Renal → Kidneys</option>
        <option value="stomach">Digestive → Stomach</option>
      </select>
    `;
    medsContainer.appendChild(row);
  };
  addMedRow(); addMedRow();
  overlay.querySelector('#ob-add-med').addEventListener('click', addMedRow);

  overlay.querySelector('#ob-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);

    const name = String(fd.get('name') || '').trim();
    const ageRaw = String(fd.get('age') || '').trim();
    const age = Number(ageRaw);
    const phone = String(fd.get('phone') || '').trim();

    const checks = [
      ['name', name.length >= 2 && name.length <= 60, 'Enter a name between 2 and 60 characters.'],
      ['age', ageRaw !== '' && Number.isInteger(age) && age >= 0 && age <= 120, 'Age must be a whole number between 0 and 120.'],
      ['phone', /^\+?[0-9][0-9 ()\-]{6,19}$/.test(phone), 'Enter a valid phone number, 7 to 20 digits.']
    ];
    const failures = checks.filter(c => !c[1]);

    overlay.querySelectorAll('[data-ob-err]').forEach(n => n.remove());
    ['name', 'age', 'phone'].forEach(f => {
      const el = overlay.querySelector(`[name="${f}"]`);
      if (el) el.style.borderColor = 'rgba(0,245,212,0.2)';
    });

    if (failures.length) {
      failures.forEach(([field, , msg]) => {
        const el = overlay.querySelector(`[name="${field}"]`);
        if (!el) return;
        el.style.borderColor = 'rgba(255,42,95,0.75)';
        const note = document.createElement('p');
        note.dataset.obErr = '1';
        note.style.cssText = 'margin:6px 0 0;font-family:"IBM Plex Mono",monospace;font-size:10.5px;font-weight:600;color:#FF2A5F;letter-spacing:0.03em;';
        note.textContent = msg;
        el.parentElement.appendChild(note);
      });
      const first = overlay.querySelector(`[name="${failures[0][0]}"]`);
      if (first) first.focus();
      return;
    }

    const conditions = fd.getAll('conditions');
    const meds = [];
    overlay.querySelectorAll('.ob-med-row').forEach(row => {
      const name = row.querySelector('.med-name').value.trim();
      if (!name) return;
      const dose = row.querySelector('.med-dose').value.trim() || '—';
      const time = row.querySelector('.med-time').value || '08:00';
      const purpose = row.querySelector('.med-purpose').value;
      const mapping = PURPOSE_TARGETS[purpose] || { targets:[], impact:'General' };
      meds.push({ name, dose, time, status:'upcoming', impact:mapping.impact, targets:mapping.targets });
    });
    const idNum = Math.floor(Math.random()*900)+100;
    PATIENTS = {
      p1: {
        id: `HM-${idNum}`,
        name,
        relation: fd.get('relation'),
        age,
        phone,
        status: 'STABLE',
        tags: conditions.length ? conditions : ['General care'],
        meds,
        organs: { brain:{val:90,state:'STEADY'}, heart:{val:85,state:'STEADY'}, lungs:{val:92,state:'STEADY'} },
        adherence: { score:85, days:[85,85,85,85,85,85,85] },
        labs: [
          {name:'Glucose (F)',unit:'mg/dL',val:110,delta:0,good:true,spark:[110,110,110,110,110,110,110]},
          {name:'BP Systolic',unit:'mmHg',val:120,delta:0,good:true,spark:[120,120,120,120,120,120,120]}
        ],
        records: [{type:'SETUP',title:'Patient profile created',date:new Date().toLocaleDateString('en-US',{month:'short',day:'numeric'}),meta:'Onboarding'}],
        tg: [{user:'Bot',text:`Profile created for <code>${name}</code>. Reminders go to ${phone}.`,time:new Date().toTimeString().slice(0,5)}]
      }
    };
    state.patientId = 'p1';
    localStorage.setItem(STORAGE_KEY, JSON.stringify(PATIENTS));
    overlay.remove();
    bootDashboard();
  });
}

// ============================================================
// THREE.JS — REALISTIC BODY
// ============================================================
let renderer, scene, camera, controls;
let bodyGroup = null;
let allMeshes = [];
let organMeshes = {};
const clock = new THREE.Clock();

function init3D() {
  const container = $('threeRoot');
  if (!container) { console.error('threeRoot missing'); return; }
  const w = container.clientWidth || 600;
  const h = container.clientHeight || 600;

  renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(w, h);
  renderer.setClearColor(0x02040A, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.2;
  container.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x02040A, 0.008);

  camera = new THREE.PerspectiveCamera(42, w/h, 0.1, 100);
  camera.position.set(0, 1.5, 4);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.target.set(0, 0.5, 0);
  controls.minDistance = 2;
  controls.maxDistance = 10;

  scene.add(new THREE.AmbientLight(0xffffff, 0.85));
  const key = new THREE.DirectionalLight(0xffffff, 1.5); key.position.set(4, 8, 6); scene.add(key);
  const rim = new THREE.DirectionalLight(0x00f5d4, 1.2); rim.position.set(-6, 4, -5); scene.add(rim);
  const fill = new THREE.DirectionalLight(0x7b2cbf, 0.9); fill.position.set(0, -3, 5); scene.add(fill);

  bodyGroup = new THREE.Group();
  scene.add(bodyGroup);

  loadBodyGLB();
  window.addEventListener('resize', () => {
    const c = $('threeRoot');
    camera.aspect = c.clientWidth / c.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(c.clientWidth, c.clientHeight);
  });

  animate();
}

function loadBodyGLB() {
  const loader = new GLTFLoader();
  console.log('⏳ Loading body.glb...');
  loader.load('body.glb',
    (gltf) => {
      const model = gltf.scene;
      console.log('✅ body.glb loaded. Total meshes:', countMeshes(model));

      // Center and scale
      const box = new THREE.Box3().setFromObject(model);
      const size = box.getSize(new THREE.Vector3());
      const center = box.getCenter(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z);
      const scale = 3.5 / maxDim;
      model.scale.setScalar(scale);
      model.position.sub(center.multiplyScalar(scale));
      model.position.y += 0.2;

      // Categorize meshes
      const keywords = {
        heart:      ['heart','cor_','cardiac','ventric','atrium'],
        lungs:      ['lung','pulmo','bronch','alveol'],
        brain:      ['brain','cerebr','cortex'],
        liver:      ['liver','hepar','hepat'],
        stomach:    ['stomach','gaster','gastric'],
        pancreas:   ['pancrea'],
        kidneys:    ['kidney','ren_','renal','nephro'],
        skeleton:   ['bone','skel','femur','tibia','humer','vertebr','rib','skull','pelvi','clavic','scapul','stern'],
        muscles:    ['musc','bicep','tricep','quadri','deltoid','pecto','glute','calf','calv'],
        nerves:     ['nerve','neuro','spin','axon']
      };

      let matchedCount = 0;
      const unmatchedNames = new Set();

      model.traverse((child) => {
        if (!child.isMesh) return;
        allMeshes.push(child);
        const rawName = (child.name || '').toLowerCase();
        let matched = false;
        for (const [organ, keys] of Object.entries(keywords)) {
          if (keys.some(k => rawName.includes(k))) {
            if (!organMeshes[organ]) organMeshes[organ] = [];
            organMeshes[organ].push(child);
            matched = true;
            matchedCount++;
            break;
          }
        }
        if (!matched) unmatchedNames.add(rawName.slice(0, 30));

        // Ensure material supports emissive
        if (child.material) {
          const mats = Array.isArray(child.material) ? child.material : [child.material];
          mats.forEach(m => {
            if (m.emissive === undefined) {
              m.emissive = new THREE.Color(0x000000);
            }
            m.transparent = true;
            m.opacity = 0.95;
            m.needsUpdate = true;
          });
        }
      });

      console.log(`📊 Matched ${matchedCount} meshes to organs.`);
      console.log('🗂️  Organ categories:', Object.keys(organMeshes).map(k => `${k}(${organMeshes[k].length})`).join(', '));
      console.log('❓ Sample unmatched mesh names:', Array.from(unmatchedNames).slice(0, 10));

      bodyGroup.add(model);

      // Badge
      const badge = document.createElement('div');
      badge.className = 'model-badge';
      badge.style.cssText = 'position:absolute;top:60px;right:14px;z-index:11;padding:6px 10px;background:rgba(0,245,212,0.1);border:1px solid rgba(0,245,212,0.35);border-radius:5px;font-family:IBM Plex Mono,monospace;font-size:9px;letter-spacing:0.08em;color:#00F5D4;';
      badge.textContent = '🎨 REAL 3D MODEL · body.glb';
      const stage = $('scannerStage');
      if (stage) stage.appendChild(badge);
    },
    (progress) => {
      if (progress.total) {
        const pct = Math.round(progress.loaded / progress.total * 100);
        console.log(`⏳ Loading: ${pct}%`);
      }
    },
    (err) => {
      console.error('❌ Failed to load body.glb:', err);
      buildFallbackBody();
    }
  );
}

function countMeshes(obj) {
  let n = 0;
  obj.traverse(c => { if (c.isMesh) n++; });
  return n;
}

function buildFallbackBody() {
  console.warn('⚠️ Using fallback body (body.glb failed to load)');
  const mat = new THREE.MeshStandardMaterial({ color:0x00f5d4, emissive:0x00f5d4, emissiveIntensity:0.5, roughness:0.5 });
  const torso = new THREE.Mesh(new THREE.BoxGeometry(1.4, 2.4, 0.8), mat); torso.position.y = 0.6; bodyGroup.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.55, 24, 24), mat); head.position.y = 2.6; bodyGroup.add(head);
  [-1,1].forEach(s => {
    const arm = new THREE.Mesh(new THREE.CapsuleGeometry(0.16, 1.6, 8, 16), mat);
    arm.position.set(s*0.95, 0.7, 0); bodyGroup.add(arm);
    const leg = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 1.8, 8, 16), mat);
    leg.position.set(s*0.3, -1.8, 0); bodyGroup.add(leg);
  });
}

// ============================================================
// HIGHLIGHT MEDICATION TARGETS
// ============================================================
let activeHighlights = [];
function highlightMed(med) {
  // Reset previous
  activeHighlights.forEach(({mesh, orig}) => {
    if (mesh.material) {
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      mats.forEach((m, i) => {
        m.emissive.copy(orig[i].emissive);
        m.emissiveIntensity = orig[i].intensity;
      });
    }
  });
  activeHighlights = [];

  const color = med.status === 'taken' ? 0x00F5D4
              : med.status === 'missed' ? 0xFF2A5F
              : 0xFFB86B;

  let hit = false;
  (med.targets || []).forEach(t => {
    const meshes = organMeshes[t];
    if (!meshes) return;
    meshes.forEach(mesh => {
      if (!mesh.material) return;
      hit = true;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const orig = mats.map(m => ({
        emissive: m.emissive.clone(),
        intensity: m.emissiveIntensity || 0
      }));
      mats.forEach(m => {
        m.emissive.setHex(color);
        m.emissiveIntensity = 1.5;
      });
      activeHighlights.push({ mesh, orig });
    });
  });

  // Pulse animation
  const startT = clock.getElapsedTime();
  const origEmissives = activeHighlights.map(a => a.orig);
  const pulseFn = () => {
    const t = clock.getElapsedTime() - startT;
    if (t > 3.5) { highlightMed({ status: med.status, targets: [] }); return; }
    const pulse = 0.5 + Math.sin(t * 6) * 0.5;
    activeHighlights.forEach(({ mesh }, idx) => {
      if (!mesh.material) return;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      mats.forEach(m => { m.emissiveIntensity = 0.8 + pulse * 2.2; });
    });
    requestAnimationFrame(pulseFn);
  };
  if (activeHighlights.length) pulseFn();

  // Toast
  if (hit) {
    const stage = $('scannerStage');
    const old = stage.querySelector('.hl-toast');
    if (old) old.remove();
    const toast = document.createElement('div');
    toast.className = 'hl-toast';
    toast.style.cssText = 'position:absolute;bottom:100px;left:50%;transform:translateX(-50%);z-index:15;padding:10px 16px;background:rgba(6,10,20,0.95);border:1px solid rgba(0,245,212,0.4);border-radius:8px;font-family:IBM Plex Mono,monospace;font-size:10px;color:#E6EDF5;pointer-events:none;';
    toast.innerHTML = `<span style="color:#00F5D4;font-weight:700;">${med.name}</span> → <span style="color:#FFE066;">${(med.targets||[]).join(' · ').toUpperCase()}</span>`;
    stage.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  } else if ((med.targets||[]).length) {
    console.warn('⚠️ No 3D meshes matched for targets:', med.targets, 'Available:', Object.keys(organMeshes));
  }
}

function animate() {
  requestAnimationFrame(animate);
  const t = clock.getElapsedTime();
  if (bodyGroup) bodyGroup.rotation.y = Math.sin(t * 0.15) * 0.12;
  if (controls) controls.update();
  if (renderer && scene && camera) renderer.render(scene, camera);
}

// ============================================================
// DOM RENDERING
// ============================================================
function renderAll() {
  const p = PATIENTS[state.patientId];
  if (!p) return;

  $('topDate').textContent = new Date().toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'}).toUpperCase();
  $('pName').textContent = p.name;
  $('pRelation').textContent = p.relation;
  $('pAge').textContent = p.age + ' yrs';
  $('pId').textContent = p.id;
  $('pPhone').href = 'tel:' + p.phone.replace(/\s/g,'');
  $('pPhoneText').textContent = p.phone;
  $('pStatus').querySelector('.status-badge__text').textContent = p.status;
  $('pStatus').classList.toggle('is-critical', p.status === 'CRITICAL');
  $('pTags').innerHTML = (p.tags||[]).map(t => `<span class="tag">${t}</span>`).join('');

  document.querySelectorAll('.pswitch').forEach(b => b.classList.toggle('is-active', b.dataset.patient === state.patientId));

  const taken = (p.meds||[]).filter(m => m.status === 'taken').length;
  $('medsCount').textContent = `${taken}/${(p.meds||[]).length}`;
  $('medList').innerHTML = (p.meds||[]).map((m, i) => `
    <div class="med" data-med-idx="${i}" title="Click to highlight affected anatomy">
      <div><p class="med__name">${m.name}</p><p class="med__meta">${m.dose}</p></div>
      <div class="med__time">${m.time}</div>
      <span class="med__status med__status--${m.status}">${m.status}</span>
      <div class="med__impact"><strong>Impact:</strong> ${m.impact}</div>
    </div>
  `).join('');
  $('medList').querySelectorAll('.med').forEach(el => {
    el.addEventListener('click', () => highlightMed(p.meds[+el.dataset.medIdx]));
  });

  const _chipBrainVal = $('chipBrainVal'); if (_chipBrainVal) _chipBrainVal.textContent = p.organs.brain.val;
  const _chipBrainState = $('chipBrainState'); if (_chipBrainState) _chipBrainState.textContent = p.organs.brain.state;
  const _chipHeartVal = $('chipHeartVal'); if (_chipHeartVal) _chipHeartVal.textContent = p.organs.heart.val;
  const _chipHeartState = $('chipHeartState'); if (_chipHeartState) _chipHeartState.textContent = p.organs.heart.state;
  const _chipLungsVal = $('chipLungsVal'); if (_chipLungsVal) _chipLungsVal.textContent = p.organs.lungs.val;
  const _chipLungsState = $('chipLungsState'); if (_chipLungsState) _chipLungsState.textContent = p.organs.lungs.state;
  const _chipAdhVal = $('chipAdhVal'); if (_chipAdhVal) _chipAdhVal.textContent = p.adherence.score;
  const _adhSt = $('chipAdhState'); if (_adhSt) _adhSt.textContent = p.adherence.score >= 80 ? 'ON TRACK' : 'NEEDS ATTENTION';

  ['brain','heart','lungs'].forEach(k => {
    const o = p.organs[k];
    const valEl = $('val-'+k);
    if (valEl) { valEl.textContent = o.val; valEl.className = 'organ-metric__value ' + o.state.toLowerCase(); }
    const badge = $('badge-'+k);
    if (badge) { badge.textContent = o.state; badge.className = 'organ-badge ' + o.state.toLowerCase(); }
    const pillId = 'pill' + k.charAt(0).toUpperCase() + k.slice(1) + 'Val';
    const pillEl = $(pillId);
    if (pillEl) pillEl.textContent = o.val + '%';
  });

  $('recordCount').textContent = (p.records||[]).length;
  $('labGrid').innerHTML = (p.labs||[]).map(l => {
    const cls = l.good ? '' : 'is-bad';
    return `<div class="lab">
      <div class="lab__head"><span class="lab__name">${l.name}</span><span class="lab__unit">${l.unit}</span></div>
      <div class="lab__row"><span class="lab__value ${cls}">${l.val}</span><span class="lab__delta ${cls}">${l.delta>0?'↑':'↓'} ${Math.abs(l.delta)}</span></div>
      <svg class="lab-svg ${cls}" viewBox="0 0 100 40" preserveAspectRatio="none">${sparkline(l.spark)}</svg>
      <div class="lab__foot"><span>7d trend</span><span class="lab__status ${cls}">${l.good?'stable':'watch'}</span></div>
    </div>`;
  }).join('');

  $('recordList').innerHTML = (p.records||[]).map(r => `
    <li class="record"><div class="record__top"><span class="record__type">${r.type}</span><span class="record__date">${r.date}</span></div>
    <div class="record__title">${r.title}</div><div class="record__meta">${r.meta}</div></li>
  `).join('');

  $('adhScore').textContent = p.adherence.score + '%';
  const days = ['M','T','W','T','F','S','S'];
  const todayIdx = (new Date().getDay() + 6) % 7;
  $('adhDays').innerHTML = (p.adherence.days||[]).map((v,i) => {
    const bg = v >= 85 ? '#00f5d4' : v >= 60 ? '#ffb86b' : '#ff2a5f';
    return `<div class="adh-day ${v<60?'bad':v<85?'mid':''} ${i===todayIdx?'is-today':''}"><div class="adh-day__bar"><i style="height:${v}%;background:${bg}"></i></div><span>${days[i]}</span><span class="adh-day__v">${v}</span></div>`;
  }).join('');

  $('tgFeed').innerHTML = (p.tg||[]).map(m => `
    <div class="tg-msg"><div class="tg-msg__avatar ${m.user==='Bot'?'':'is-user'}">${m.user==='Bot'?'R':'C'}</div>
    <div><div class="tg-msg__top"><span class="tg-msg__name">${m.user}</span><span class="tg-msg__time">${m.time}</span></div>
    <div class="tg-msg__text">${m.text}</div></div></div>
  `).join('');
}

function sparkline(arr) {
  if (!arr || arr.length < 2) return '';
  const mn = Math.min(...arr), mx = Math.max(...arr), r = mx - mn || 1;
  const pts = arr.map((v,i) => `${(i/(arr.length-1))*100},${35-((v-mn)/r)*28}`).join(' ');
  return `<polygon class="lab-svg__area" points="0,40 ${pts} 100,40"/><polyline class="lab-svg__line" points="${pts}"/>`;
}

function drawWave(id, color, baseline, variance) {
  const cv = $(id); if (!cv) return;
  const ctx = cv.getContext('2d');
  const dpr = Math.min(window.devicePixelRatio, 2);
  const w = cv.clientWidth || 300, h = 80;
  cv.width = w*dpr; cv.height = h*dpr;
  ctx.scale(dpr, dpr);
  const col = '#' + color.toString(16).padStart(6,'0');
  let t = 0;
  const frame = () => {
    if (!document.body.contains(cv)) return;
    ctx.clearRect(0,0,w,h);
    ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.shadowBlur = 8; ctx.shadowColor = col;
    ctx.beginPath();
    for (let x = 0; x <= w; x += 2) {
      const phase = (x/w)*Math.PI*6 + t*0.06;
      const y = h/2 + Math.sin(phase)*variance + (Math.random()-0.5)*baseline;
      x===0 ? ctx.moveTo(x,y) : ctx.lineTo(x,y);
    }
    ctx.stroke(); t++;
    requestAnimationFrame(frame);
  };
  frame();
}

// ============================================================
// EVENTS + BOOT
// ============================================================
function wireEvents() {
  document.querySelectorAll('.pswitch').forEach(b => {
    b.addEventListener('click', () => { state.patientId = b.dataset.patient; renderAll(); });
  });

  const resetBtn = $('resetCameraBtn');
  if (resetBtn) resetBtn.addEventListener('click', () => {
    if (camera && controls) {
      camera.position.set(0, 1.5, 4);
      controls.target.set(0, 0.5, 0);
    }
  });

  document.querySelectorAll('.chip[data-organ]').forEach(c => {
    c.addEventListener('click', () => {
      const organ = c.dataset.organ;
      const p = PATIENTS[state.patientId];
      const o = p.organs[organ];
      if (o) {
        $('focusName').textContent = organ.toUpperCase();
        $('focusState').textContent = `${o.val}% routine · ${o.state}`;
      }
    });
  });
  document.querySelectorAll('.panel--organ').forEach(c => {
    c.addEventListener('click', () => {
      const organ = c.dataset.organ;
      const p = PATIENTS[state.patientId];
      const o = p.organs[organ];
      if (o) {
        $('focusName').textContent = organ.toUpperCase();
        $('focusState').textContent = `${o.val}% routine · ${o.state}`;
      }
    });
  });
}

function bootDashboard() {
  renderAll();
  wireEvents();
  /* 3D removed — chart lives in center panel */
  drawWave('wave-brain', 0xC084FC, 3, 16);
  drawWave('wave-heart', 0xFF2A5F, 2, 22);
  drawWave('wave-lungs', 0x00F5D4, 2, 18);
  drawWave('ecgCanvas',  0x00F5D4, 2, 26);
}

window.addEventListener('load', () => {
  console.log('=== v17 boot ===');
  const saved = localStorage.getItem(STORAGE_KEY);
  if (!saved) showOnboarding();
  else bootDashboard();

  // Add "New Patient" button
  const topbar = document.querySelector('.topbar__right');
  if (topbar && !$('addPatientBtn')) {
    const btn = document.createElement('button');
    btn.id = 'addPatientBtn';
    btn.className = 'btn-alert';
    btn.style.cssText = 'border-color:rgba(255,184,107,0.5);color:#FFB86B;';
    btn.innerHTML = '<span class="btn-alert__icon">+</span><span class="btn-alert__text">NEW PATIENT</span>';
    btn.addEventListener('click', () => { localStorage.removeItem(STORAGE_KEY); location.reload(); });
    topbar.appendChild(btn);
  }
});


// ============================================
// MAIN CHART — the plan's "one chart per lab value"
// ============================================
const CHART_DATA = {
  glucose: { label: 'Glucose', unit: 'mg/dL', values: [156,148,144,139,132,128,130], dates: ['Jun','Jul','Aug','Sep','Oct','Nov','Dec'], min: 60, max: 200, target: 140 },
  hba1c:   { label: 'HbA1c',   unit: '%',     values: [7.6,7.5,7.4,7.2,7.0,6.9,6.9], dates: ['Jun','Jul','Aug','Sep','Oct','Nov','Dec'], min: 4, max: 10, target: 7 },
  bp:      { label: 'BP',      unit: 'mmHg',  values: [148,146,144,142,140,138,138], dates: ['Jun','Jul','Aug','Sep','Oct','Nov','Dec'], min: 80, max: 180, target: 140 },
  chol:    { label: 'Chol',    unit: 'mg/dL', values: [200,204,208,210,214,212,212], dates: ['Jun','Jul','Aug','Sep','Oct','Nov','Dec'], min: 100, max: 240, target: 200 }
};
let currentMetric = 'glucose';

function initChart() {
  document.querySelectorAll('.chart-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      currentMetric = btn.dataset.metric;
      document.querySelectorAll('.chart-tab').forEach(b => b.classList.toggle('is-active', b === btn));
      renderMainChart();
    });
  });
  renderMainChart();
}

function renderMainChart() {
  const d = CHART_DATA[currentMetric];
  if (!d) return;
  const cur = d.values[d.values.length - 1];
  const delta = cur - d.values[0];
  const improving = delta <= 0;

  const $v = document.getElementById('chartValue');
  const $u = document.getElementById('chartUnit');
  const $delta = document.getElementById('chartDelta');
  const $t = document.getElementById('chartTarget');
  const $tu = document.getElementById('chartTargetUnit');
  if ($v) $v.textContent = cur;
  if ($u) $u.textContent = d.unit;
  if ($t) $t.textContent = d.target;
  if ($tu) $tu.textContent = d.unit;
  if ($delta) {
    $delta.textContent = (delta > 0 ? '↑ ' : '↓ ') + Math.abs(delta);
    $delta.style.color = improving ? '#00F5D4' : '#FF2A5F';
  }

  const svg = document.getElementById('mainChart');
  if (!svg) return;

  const W = 800, H = 340, PAD_L = 55, PAD_R = 20, PAD_T = 20, PAD_B = 50;
  const cW = W - PAD_L - PAD_R;
  const cH = H - PAD_T - PAD_B;
  const range = d.max - d.min;

  let grid = '';
  for (let i = 0; i <= 4; i++) {
    const y = PAD_T + (cH * i / 4);
    const v = d.max - (range * i / 4);
    grid += `<line x1="${PAD_L}" y1="${y}" x2="${W-PAD_R}" y2="${y}" stroke="rgba(120,160,190,0.10)" stroke-width="1"/>`;
    grid += `<text x="${PAD_L-10}" y="${y+4}" text-anchor="end" fill="#5F7286" font-family="IBM Plex Mono, monospace" font-size="10">${Math.round(v)}</text>`;
  }

  const tY = PAD_T + cH * ((d.max - d.target) / range);
  const targetLine = `<line x1="${PAD_L}" y1="${tY}" x2="${W-PAD_R}" y2="${tY}" stroke="rgba(255,184,107,0.45)" stroke-width="1" stroke-dasharray="4 4"/><text x="${W-PAD_R-4}" y="${tY-8}" text-anchor="end" fill="#FFB86B" font-family="IBM Plex Mono, monospace" font-size="9">TARGET ${d.target}</text>`;

  const pts = d.values.map((v, i) => ({
    x: PAD_L + cW * i / (d.values.length - 1),
    y: PAD_T + cH * ((d.max - v) / range)
  }));

  const poly = pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  const area = `M${pts[0].x.toFixed(1)},${(H-PAD_B).toFixed(1)} L` + pts.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' L') + ` L${pts[pts.length-1].x.toFixed(1)},${(H-PAD_B).toFixed(1)} Z`;

  const lineColor = improving ? '#00F5D4' : '#FF2A5F';
  const areaColor = improving ? 'rgba(0,245,212,0.12)' : 'rgba(255,42,95,0.12)';
  const dots = pts.map(p => `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="4" fill="${lineColor}" filter="drop-shadow(0 0 4px ${lineColor})"/>`).join('');
  const xLabels = d.dates.map((lbl, i) => {
    const x = PAD_L + cW * i / (d.dates.length - 1);
    return `<text x="${x.toFixed(1)}" y="${H-PAD_B+22}" text-anchor="middle" fill="#5F7286" font-family="IBM Plex Mono, monospace" font-size="10">${lbl}</text>`;
  }).join('');

  svg.innerHTML = `${grid}${targetLine}<path d="${area}" fill="${areaColor}"/><polyline points="${poly}" fill="none" stroke="${lineColor}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>${dots}${xLabels}`;
}

window.addEventListener('load', () => setTimeout(initChart, 150));


// ============================================
// BODY SVG INTERACTIVITY
// ============================================
function initBodySvg() {
  document.querySelectorAll('.body-organ').forEach(el => {
    el.style.cursor = 'pointer';
    el.addEventListener('click', () => {
      const organ = el.dataset.organ;
      focusOrgan(organ);
      el.classList.add('is-pulsing');
      setTimeout(() => el.classList.remove('is-pulsing'), 1800);
    });
  });
  document.querySelectorAll('.organ-pill').forEach(el => {
    el.addEventListener('click', () => {
      const organ = el.dataset.organ;
      focusOrgan(organ);
      const target = document.querySelector('.body-organ[data-organ="' + organ + '"]');
      if (target) {
        target.classList.add('is-pulsing');
        setTimeout(() => target.classList.remove('is-pulsing'), 1800);
      }
    });
  });
}

window.addEventListener('load', () => setTimeout(initBodySvg, 200));
