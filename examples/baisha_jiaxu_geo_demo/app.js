(function () {
  'use strict';

  // Public-facing georeference for this concept demo. The WGS‑84 value is derived
  // from the Fang.com Place.geo field (assumed BD‑09) and cross-checked against
  // a map reference point at the district Party school about 112 m east.
  const SITE = Object.freeze({
    lat: 30.48007717485435,
    lon: 114.27246168148342,
    name: '武汉 · 洪山区 / 白沙三路 × 白沙西路'
  });

  // GLB footprint in Cesium local ENU coordinates after Cesium's Y-up → Z-up
  // conversion. Values come from the cutaway GLB bounds (x 0..11.11,
  // glTF z −10.23..0, i.e. 10.23 m north–south).
  const MODEL_CENTER = Object.freeze({ east: 5.55, north: 5.11 });
  const FOOTPRINT = Object.freeze({ width: 11.12, depth: 10.24 });
  const MODEL_LIFT = 0.25;

  const MODELS = Object.freeze({
    cutaway: {
      url: 'assets/models/baisha_jiaxu_cutaway.glb',
      label: '1.35 m 剖切模型'
    },
    full: {
      url: 'assets/models/baisha_jiaxu_model.glb',
      label: '完整彩模'
    }
  });

  // distance = metres from target; heading = degrees clockwise from north;
  // pitch = degrees above horizon from straight down (−90 is nadir).
  const VIEWS = Object.freeze({
    overview: { distance: 610, heading: 28, pitch: -51, targetHeight: 2.0, label: '街区' },
    site: { distance: 24.5, distanceNarrow: 30, heading: 32, pitch: -31, targetHeight: 0.85, label: '地块' },
    top: { distance: 24, heading: 0, pitch: -89.6, targetHeight: 0.45, label: '俯瞰' }
  });

  const REFERENCE = Object.freeze({
    school: { lon: 114.2736251, lat: 30.4799631 },
    roadSouth: { lon: 114.2750112, lat: 30.4805035 },
    roadWest: { lon: 114.2744313, lat: 30.4842531 }
  });

  const reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const params = new URLSearchParams(window.location.search);
  const requestedView = params.get('view');
  const requestedModel = params.get('model');
  const startView = requestedView && VIEWS[requestedView] ? requestedView : 'overview';
  const startModel = requestedModel && MODELS[requestedModel] ? requestedModel : 'cutaway';
  const autoDive = !requestedView && !reduceMotion;

  const state = {
    viewer: null,
    models: {},
    currentView: null,
    currentModel: startModel,
    ready: false,
    autoDiveTimer: null,
    reticleVisible: false,
    siteEnu: null,
    siteTarget: null,
    reticlePoint: null
  };

  const ui = {
    loader: document.getElementById('map-loading'),
    loaderBar: document.getElementById('loader-progress-bar'),
    loaderStatus: document.getElementById('loader-status'),
    loaderError: document.getElementById('loader-error'),
    live: document.getElementById('live-status'),
    reticle: document.getElementById('site-reticle'),
    hudAlt: document.getElementById('hud-alt'),
    hudPitch: document.getElementById('hud-pitch'),
    hudHeading: document.getElementById('hud-heading'),
    hudRange: document.getElementById('hud-range'),
    compassRose: document.getElementById('compass-rose'),
    scaleBar: document.getElementById('scale-bar'),
    scaleLabel: document.getElementById('scale-label'),
    dialog: document.getElementById('method-dialog')
  };

  // Expose a narrow, documented handle for QA and deep links.
  window.__GEO__ = {
    SITE,
    VIEWS,
    MODELS,
    state,
    ready: null,
    setView: function (name, options) {
      goToView(name, !options || options.animate !== false);
    },
    setModel: function (name) {
      useModel(name);
    },
    getCameraInfo: function () {
      if (!state.viewer) return null;
      const camera = state.viewer.camera;
      return {
        heading: Cesium.Math.toDegrees(camera.heading),
        pitch: Cesium.Math.toDegrees(camera.pitch),
        height: camera.positionCartographic.height,
        currentView: state.currentView,
        currentModel: state.currentModel
      };
    }
  };

  function delay(ms) {
    return new Promise(function (resolve) { window.setTimeout(resolve, ms); });
  }

  function updateLoader(percent, text) {
    if (ui.loaderBar) ui.loaderBar.style.width = Math.max(0, Math.min(100, percent)) + '%';
    if (ui.loaderStatus && text) ui.loaderStatus.textContent = text;
  }

  function announce(text) {
    if (!ui.live) return;
    ui.live.textContent = '';
    window.setTimeout(function () { ui.live.textContent = text; }, 25);
  }

  function fail(message, error) {
    if (error) console.error('[Geo Fieldnote]', error);
    if (ui.loaderError) {
      ui.loaderError.hidden = false;
      ui.loaderError.textContent = message;
    }
    if (ui.loaderStatus) ui.loaderStatus.textContent = '无法建立地理场景';
    if (ui.loaderBar) ui.loaderBar.style.background = '#ff7c43';
    if (ui.loader) ui.loader.classList.add('is-error');
  }

  function setPressed(containerSelector, attr, value) {
    document.querySelectorAll(containerSelector).forEach(function (button) {
      const pressed = button.getAttribute(attr) === value;
      button.setAttribute('aria-pressed', pressed ? 'true' : 'false');
    });
  }

  function bindInterface() {
    document.querySelectorAll('.view-tabs [data-view]').forEach(function (button) {
      button.addEventListener('click', function () {
        cancelAutoDive();
        goToView(button.getAttribute('data-view'), true);
      });
    });
    document.querySelectorAll('[data-view-target]').forEach(function (button) {
      button.addEventListener('click', function () {
        cancelAutoDive();
        goToView(button.getAttribute('data-view-target') || 'site', true);
      });
    });
    document.querySelectorAll('.model-tabs [data-model]').forEach(function (button) {
      button.addEventListener('click', function () {
        useModel(button.getAttribute('data-model'));
      });
    });

    const openers = [document.getElementById('open-method'), document.getElementById('open-sources')];
    openers.forEach(function (button) {
      if (!button) return;
      button.addEventListener('click', function () {
        if (typeof ui.dialog.showModal === 'function') ui.dialog.showModal();
        else ui.dialog.setAttribute('open', '');
      });
    });
    const close = document.getElementById('close-method');
    if (close) close.addEventListener('click', function () { ui.dialog.close(); });
    ui.dialog.addEventListener('click', function (event) {
      if (event.target === ui.dialog) ui.dialog.close();
    });
    const jump = document.getElementById('dialog-goto-site');
    if (jump) {
      jump.addEventListener('click', function () {
        ui.dialog.close();
        cancelAutoDive();
        goToView('site', true);
      });
    }
  }

  function cancelAutoDive() {
    if (state.autoDiveTimer) {
      window.clearTimeout(state.autoDiveTimer);
      state.autoDiveTimer = null;
    }
  }

  function addCreditContainer() {
    const credit = document.createElement('div');
    credit.id = 'map-credit';
    credit.className = 'map-credit';
    credit.setAttribute('aria-label', '底图与引擎来源');
    document.getElementById('map-stage').appendChild(credit);
    return credit;
  }

  function createViewer() {
    const credit = addCreditContainer();
    const viewer = new Cesium.Viewer('cesiumContainer', {
      animation: false,
      timeline: false,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      infoBox: false,
      sceneModePicker: false,
      selectionIndicator: false,
      fullscreenButton: false,
      navigationHelpButton: false,
      scene3DOnly: true,
      shouldAnimate: false,
      baseLayer: false,
      terrainProvider: new Cesium.EllipsoidTerrainProvider(),
      creditContainer: credit
    });

    state.viewer = viewer;
    state.siteEnu = Cesium.Transforms.eastNorthUpToFixedFrame(
      Cesium.Cartesian3.fromDegrees(SITE.lon, SITE.lat, 0)
    );
    state.siteTarget = localPoint(0, 0, VIEWS.site.targetHeight);
    state.reticlePoint = localPoint(0, 0, 0.12);

    viewer.clock.currentTime = Cesium.JulianDate.fromIso8601('2026-06-21T04:20:00Z');
    viewer.clock.shouldAnimate = false;

    const scene = viewer.scene;
    scene.backgroundColor = Cesium.Color.fromCssColorString('#071416');
    scene.globe.enableLighting = false;
    scene.globe.depthTestAgainstTerrain = false;
    scene.fog.enabled = true;
    scene.fog.minimumBrightness = 0.02;
    viewer.camera.frustum.fov = Cesium.Math.toRadians(50);

    const controller = scene.screenSpaceCameraController;
    controller.minimumZoomDistance = 7;
    controller.maximumZoomDistance = 1900;
    controller.enableCollisionDetection = true;

    const imagery = viewer.imageryLayers.addImageryProvider(
      new Cesium.UrlTemplateImageryProvider({
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        credit: new Cesium.Credit(
          '<a href="https://www.esri.com/en-us/arcgis/products/arcgis-living-atlas/mapping/world-imagery" target="_blank" rel="noopener noreferrer">Esri World Imagery</a> · Maxar · Earthstar Geographics · GIS User Community'
        ),
        maximumLevel: 19,
        tileWidth: 256,
        tileHeight: 256
      })
    );
    imagery.brightness = 0.9;
    imagery.contrast = 1.03;
    imagery.saturation = 0.84;
    imagery.gamma = 1.0;

    return viewer;
  }

  function localPoint(east, north, up) {
    return Cesium.Matrix4.multiplyByPoint(
      state.siteEnu,
      new Cesium.Cartesian3(east, north, up || 0),
      new Cesium.Cartesian3()
    );
  }

  function wgsPointFromLocal(east, north, up) {
    const point = localPoint(east, north, up || 0);
    const carto = Cesium.Ellipsoid.WGS84.cartesianToCartographic(point);
    return {
      lon: Cesium.Math.toDegrees(carto.longitude),
      lat: Cesium.Math.toDegrees(carto.latitude),
      height: carto.height
    };
  }

  function addFootprintAndContext(viewer) {
    // A thin ground outline around the cutaway model's true footprint.
    const hw = FOOTPRINT.width / 2;
    const hd = FOOTPRINT.depth / 2;
    const corners = [
      [-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd], [-hw, -hd]
    ].map(function (corner) {
      const p = wgsPointFromLocal(corner[0], corner[1], 0.16);
      return Cesium.Cartesian3.fromDegrees(p.lon, p.lat, p.height);
    });
    viewer.entities.add({
      id: 'model-footprint-outline',
      polyline: {
        positions: corners,
        width: 1.2,
        arcType: Cesium.ArcType.NONE,
        material: new Cesium.PolylineDashMaterialProperty({
          color: Cesium.Color.fromCssColorString('#ff8e58').withAlpha(0.86),
          dashLength: 8,
          dashPattern: 0x0F0F
        })
      }
    });

    const paper = Cesium.Color.fromCssColorString('#f8f0df');
    const ink = Cesium.Color.fromCssColorString('#061213');
    const labelBase = {
      font: '600 13px "Microsoft YaHei", sans-serif',
      style: Cesium.LabelStyle.FILL_AND_OUTLINE,
      outlineWidth: 3,
      fillColor: paper,
      outlineColor: ink,
      verticalOrigin: Cesium.VerticalOrigin.CENTER,
      horizontalOrigin: Cesium.HorizontalOrigin.LEFT,
      disableDepthTestDistance: Number.POSITIVE_INFINITY,
      distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 1550)
    };

    const schoolPosition = Cesium.Cartesian3.fromDegrees(
      REFERENCE.school.lon, REFERENCE.school.lat, 2
    );
    viewer.entities.add({
      id: 'reference-party-school',
      position: schoolPosition,
      point: {
        pixelSize: 7,
        color: Cesium.Color.fromCssColorString('#ffdca9'),
        outlineColor: ink,
        outlineWidth: 2,
        disableDepthTestDistance: Number.POSITIVE_INFINITY
      },
      label: Object.assign({}, labelBase, {
        text: '区委党校 · 地图检索点',
        pixelOffset: new Cesium.Cartesian2(13, -1)
      })
    });

    // A dashed 112 m reference from the site anchor to the school map marker.
    const anchorPosition = Cesium.Cartesian3.fromDegrees(SITE.lon, SITE.lat, 1.4);
    viewer.entities.add({
      id: 'school-reference-line',
      polyline: {
        positions: [anchorPosition, schoolPosition],
        width: 1.1,
        arcType: Cesium.ArcType.GEODESIC,
        material: new Cesium.PolylineDashMaterialProperty({
color: Cesium.Color.fromCssColorString('#ffe0b8').withAlpha(0.8),
          dashLength: 12,
          dashPattern: 0xFFFF
        })
      },
      position: Cesium.Cartesian3.fromDegrees(
        (SITE.lon + REFERENCE.school.lon) / 2,
        (SITE.lat + REFERENCE.school.lat) / 2,
        1.4
      ),
      label: Object.assign({}, labelBase, {
        text: '≈ 112 m',
        font: '500 11px "Cascadia Mono", Consolas, monospace',
        horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
        pixelOffset: new Cesium.Cartesian2(0, -12),
        showBackground: true,
        backgroundColor: Cesium.Color.fromCssColorString('#071416').withAlpha(0.7),
        backgroundPadding: new Cesium.Cartesian2(5, 2)
      })
    });

    viewer.entities.add({
      id: 'road-baisha-south',
      position: Cesium.Cartesian3.fromDegrees(REFERENCE.roadSouth.lon, REFERENCE.roadSouth.lat, 0.2),
      label: Object.assign({}, labelBase, {
        text: '白 沙 三 路',
        font: '500 11px "Microsoft YaHei", sans-serif',
        fillColor: paper.withAlpha(0.9),
        horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
        pixelOffset: new Cesium.Cartesian2(0, 0)
      })
    });
    viewer.entities.add({
      id: 'road-baisha-west',
      position: Cesium.Cartesian3.fromDegrees(REFERENCE.roadWest.lon, REFERENCE.roadWest.lat, 0.2),
      label: Object.assign({}, labelBase, {
        text: '白 沙 西 路',
        font: '500 11px "Microsoft YaHei", sans-serif',
        fillColor: paper.withAlpha(0.9),
        horizontalOrigin: Cesium.HorizontalOrigin.CENTER,
        pixelOffset: new Cesium.Cartesian2(0, 0)
      })
    });
  }

  function buildModelMatrix() {
    // Both GLBs share one origin. Shift them so the cutaway footprint's
    // geometric centre sits on the geodetic anchor, not its north lobby edge.
    // Cesium's glTF axis conversion places the exported Blender X axis on
    // local +Y, so rotate -90° about the local up axis before centring.
    const rotation = Cesium.Matrix3.fromRotationZ(
      -Cesium.Math.PI_OVER_TWO,
      new Cesium.Matrix3()
    );
    const localTransform = Cesium.Matrix4.fromRotationTranslation(
      rotation,
      new Cesium.Cartesian3(-MODEL_CENTER.east, -MODEL_CENTER.north, MODEL_LIFT),
      new Cesium.Matrix4()
    );
    return Cesium.Matrix4.multiply(state.siteEnu, localTransform, new Cesium.Matrix4());
  }

  async function loadModel(viewer, name) {
    const model = await Cesium.Model.fromGltfAsync({
      url: MODELS[name].url,
      modelMatrix: buildModelMatrix(),
      show: name === startModel,
      shadows: Cesium.ShadowMode.DISABLED,
      allowPicking: false,
      credit: 'Show-flat reconstruction · project archive'
    });
    viewer.scene.primitives.add(model);
    state.models[name] = model;
    return model;
  }

  function computeView(viewName) {
    const preset = VIEWS[viewName];
    if (!preset) return null;
    const heading = Cesium.Math.toRadians(preset.heading);
    const pitch = Cesium.Math.toRadians(preset.pitch);
    const distance = preset.distanceNarrow && window.innerWidth <= 820
      ? preset.distanceNarrow
      : preset.distance;
    const target = localPoint(0, 0, preset.targetHeight);
    const localDirection = new Cesium.Cartesian3(
      Math.sin(heading) * Math.cos(pitch),
      Math.cos(heading) * Math.cos(pitch),
      Math.sin(pitch)
    );
    const enu = Cesium.Transforms.eastNorthUpToFixedFrame(target);
    const rotation = Cesium.Matrix4.getMatrix3(enu, new Cesium.Matrix3());
    const direction = Cesium.Matrix3.multiplyByVector(rotation, localDirection, new Cesium.Cartesian3());
    const destination = Cesium.Cartesian3.subtract(
      target,
      Cesium.Cartesian3.multiplyByScalar(direction, distance, new Cesium.Cartesian3()),
      new Cesium.Cartesian3()
    );
    return {
      destination: destination,
      orientation: { heading: heading, pitch: pitch, roll: 0 }
    };
  }

  function syncUrl() {
    if (!window.history || typeof window.history.replaceState !== 'function') return;
    try {
      const url = new URL(window.location.href);
      if (state.currentView) url.searchParams.set('view', state.currentView);
      url.searchParams.set('model', state.currentModel);
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (error) {
      // file:// previews and hosted sub-path rewrites can reject replaceState.
    }
  }

  function goToView(viewName, animate) {
    if (!state.viewer || !VIEWS[viewName]) return;
    const cameraView = computeView(viewName);
    state.currentView = viewName;
    setPressed('.view-tabs [data-view]', 'data-view', viewName);
    state.reticleVisible = viewName === 'overview';
    ui.reticle.style.setProperty('--ret-opacity', state.reticleVisible ? '1' : '0');
    syncUrl();

    if (animate && !reduceMotion) {
      state.viewer.camera.flyTo({
        destination: cameraView.destination,
        orientation: cameraView.orientation,
        duration: viewName === 'overview' ? 2.25 : 1.9,
        easingFunction: Cesium.EasingFunction.QUADRATIC_IN_OUT
      });
    } else {
      state.viewer.camera.setView(cameraView);
    }
    announce('视角：' + VIEWS[viewName].label);
  }

  function useModel(name) {
    if (!MODELS[name]) return;
    const next = state.models[name];
    if (!next) return;
    Object.keys(state.models).forEach(function (key) {
      if (state.models[key]) state.models[key].show = key === name;
    });
    state.currentModel = name;
    setPressed('.model-tabs [data-model]', 'data-model', name);
    syncUrl();
    announce('模型：' + MODELS[name].label);
  }

  function niceScale(rawMeters) {
    const values = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000];
    let best = values[0];
    let bestDelta = Math.abs(values[0] - rawMeters);
    for (let i = 1; i < values.length; i += 1) {
      const delta = Math.abs(values[i] - rawMeters);
      if (delta < bestDelta) {
        best = values[i];
        bestDelta = delta;
      }
    }
    return best;
  }

  function startHud(viewer) {
    const anchor = localPoint(0, 0, 0.85);
    let lastUpdate = 0;
    let lastScale = 0;

    viewer.scene.postRender.addEventListener(function () {
      const now = window.performance.now();
      if (now - lastUpdate < 110) return;
      lastUpdate = now;
      if (!state.ready) return;

      const camera = viewer.camera;
      const height = Math.max(0, camera.positionCartographic.height);
      const heading = ((Cesium.Math.toDegrees(camera.heading) % 360) + 360) % 360;
      const pitch = Cesium.Math.toDegrees(camera.pitch);
      const range = Cesium.Cartesian3.distance(camera.position, anchor);

      ui.hudAlt.textContent = height >= 100 ? Math.round(height) + ' m' : height.toFixed(1) + ' m';
      ui.hudPitch.textContent = pitch.toFixed(1) + '°';
      ui.hudHeading.textContent = heading.toFixed(0).padStart(3, '0') + '°';
      ui.hudRange.textContent = range >= 100 ? Math.round(range) + ' m' : range.toFixed(1) + ' m';
      ui.compassRose.setAttribute('transform', 'rotate(' + (-heading).toFixed(2) + ' 32 32)');

      // Scale bar: a horizon-distance approximation, adequate for a HUD and
      // not advertised as survey instrumentation.
      const fov = camera.frustum.fovy;
      const viewportHeight = viewer.canvas.clientHeight || 1;
      const mpp = (2 * Math.max(height, 1) * Math.tan(fov / 2)) / viewportHeight;
      const raw = 78 * mpp;
      const nice = niceScale(raw);
      if (Math.abs(nice - lastScale) > 0.0001) {
        lastScale = nice;
        ui.scaleLabel.textContent = nice.toLocaleString('en-US') + ' m';
      }
      const px = Math.max(34, Math.min(92, nice / Math.max(mpp, 0.0001)));
      ui.scaleBar.style.width = px.toFixed(1) + 'px';

      if (state.reticleVisible) {
        const win = Cesium.SceneTransforms.worldToWindowCoordinates(viewer.scene, state.reticlePoint);
        const rect = viewer.canvas.getBoundingClientRect();
        if (win && win.x > -80 && win.y > -80 && win.x < rect.width + 80 && win.y < rect.height + 80) {
          ui.reticle.style.left = win.x.toFixed(1) + 'px';
          ui.reticle.style.top = win.y.toFixed(1) + 'px';
        } else {
          ui.reticle.style.setProperty('--ret-opacity', '0');
        }
      }
    });
  }

  function waitForInitialTiles(viewer, timeout) {
    return new Promise(function (resolve) {
      if (viewer.scene.globe.tilesLoaded) {
        resolve();
        return;
      }
      let settled = false;
      let timer = null;
      let remove = null;
      function finish() {
        if (settled) return;
        settled = true;
        if (timer) window.clearTimeout(timer);
        if (typeof remove === 'function') remove();
        resolve();
      }
      timer = window.setTimeout(finish, timeout || 5500);
      remove = viewer.scene.globe.tileLoadProgressEvent.addEventListener(function (remaining) {
        if (remaining === 0) finish();
      });
    });
  }

  async function boot() {
    bindInterface();
    updateLoader(7, '确认 WGS 84 锚点…');
    await delay(reduceMotion ? 0 : 280);

    if (window.location.protocol === 'file:') {
      fail('请通过本地 HTTP 服务打开本页，例如在项目目录运行：python -m http.server 8787');
      return;
    }
    if (!window.Cesium) {
      fail('Cesium 运行时没有载入。请确认 vendor/cesium/ 文件夹完整，并通过 HTTP 服务访问本页。');
      return;
    }

    state.ready = new Promise(function (resolve, reject) {
      const run = async function () {
        try {
          updateLoader(19, '初始化三维地球与相机…');
          const viewer = createViewer();
          await delay(40);

          updateLoader(40, '叠加 Esri World Imagery…');
          addFootprintAndContext(viewer);
          startHud(viewer);

          // Start in the neighbourhood, then let the site view become the
          // focus once the model has landed. Deep links opt out of the dive.
          goToView(startView === 'site' ? 'overview' : startView, false);
          if (startView === 'site') state.currentView = null;

          updateLoader(57, '装配 1,255 件剖切模型部件…');
          let finished = 0;
          const loaded = Object.keys(MODELS).map(async function (name) {
            const model = await loadModel(viewer, name);
            finished += 1;
            updateLoader(finished === 1 ? 79 : 94,
              finished === 1 ? '校准剖切模型与街区尺度…' : '准备北向俯瞰视角…');
            return model;
          });

          try {
            await Promise.all(loaded);
          } catch (modelError) {
            console.error('[Geo Fieldnote] model load error', modelError);
            fail('三维模型未能载入。请确认 assets/models/ 下的两个 GLB 文件完整，且通过本地 HTTP 服务访问。', modelError);
            reject(modelError);
            return;
          }

          useModel(startModel);
          updateLoader(96, '等待卫星影像瓦片…');
          await waitForInitialTiles(viewer, 5500);

          updateLoader(100, '地理场景就绪');
          await delay(350);
          state.readyFlag = true;
          document.body.classList.add('is-ready');
          window.dispatchEvent(new CustomEvent('geo-ready'));

          if (startView === 'overview') {
            if (autoDive) {
              state.autoDiveTimer = window.setTimeout(function () {
                state.autoDiveTimer = null;
                goToView('site', true);
              }, 1150);
            }
          } else {
            goToView(startView, false);
          }
          resolve(true);
        } catch (error) {
          fail('三维地理场景初始化失败：' + (error && error.message ? error.message : '未知错误'), error);
          reject(error);
        }
      };
      run();
    });
    window.__GEO__.ready = state.ready;

    // Keep the initial ready callback from producing an unhandled rejection
    // if a browser blocks WebGL — the loader already shows the explanation.
    state.ready.catch(function () {});
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
