/*
 * CesiumJS geo-placement helpers for a metre-scale house GLB.
 *
 * Drop this file next to app.js and load it after Cesium.js:
 *   <script defer src="vendor/cesium/Cesium.js"></script>
 *   <script defer src="cesium_geo_placement.js"></script>
 *   <script defer src="app.js"></script>
 *
 * Placement values in metres come from inspect_glb_geo.py. Units stay 1:1:
 * glTF 2.0 uses metres, Cesium's ENU frame uses metres, and this module never
 * adds a scale factor. Those metres describe the reconstruction, not a survey.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.CesiumGeoPlacement = api;
}(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function () {
  'use strict';

  function number(value, label, fallback) {
    var chosen = value === undefined || value === null ? fallback : value;
    if (typeof chosen !== 'number' || !isFinite(chosen)) {
      throw new TypeError(label + ' must be a finite number');
    }
    return chosen;
  }

  function createSite(Cesium, anchor) {
    if (!Cesium || !Cesium.Transforms || !Cesium.Cartesian3) {
      throw new Error('Cesium runtime is required');
    }
    var lon = number(anchor.lon, 'anchor.lon', undefined);
    var lat = number(anchor.lat, 'anchor.lat', undefined);
    var height = number(anchor.heightMeters, 'anchor.heightMeters', 0);
    if (lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      throw new RangeError('anchor latitude/longitude is out of range');
    }
    var siteEnu = Cesium.Transforms.eastNorthUpToFixedFrame(
      Cesium.Cartesian3.fromDegrees(lon, lat, height)
    );

    function localPoint(east, north, up, result) {
      var local = new Cesium.Cartesian3(
        number(east, 'east', 0),
        number(north, 'north', 0),
        number(up, 'up', 0)
      );
      return Cesium.Matrix4.multiplyByPoint(
        siteEnu,
        local,
        result || new Cesium.Cartesian3()
      );
    }

    function toCartographic(east, north, up) {
      var cartographic = Cesium.Ellipsoid.WGS84.cartesianToCartographic(
        localPoint(east, north, up)
      );
      return {
        lon: Cesium.Math.toDegrees(cartographic.longitude),
        lat: Cesium.Math.toDegrees(cartographic.latitude),
        heightMeters: cartographic.height
      };
    }

    return Object.freeze({
      anchor: Object.freeze({ lon: lon, lat: lat, heightMeters: height }),
      siteEnu: siteEnu,
      localPoint: localPoint,
      toCartographic: toCartographic
    });
  }

  function buildModelMatrix(Cesium, site, placement, result) {
    if (!site || !site.siteEnu) throw new TypeError('site from createSite() is required');
    var centerEast = number(placement.centerEastMeters, 'placement.centerEastMeters', undefined);
    var centerNorth = number(placement.centerNorthMeters, 'placement.centerNorthMeters', undefined);
    var lift = number(placement.liftMeters, 'placement.liftMeters', 0.25);
    var yaw = number(placement.yawDegrees, 'placement.yawDegrees', -90);

    // Default -90° maps Cesium's axis-corrected local (east=z, north=x, up=y)
    // to east=+glTF.x, north=-glTF.z, up=+glTF.y. No scale is applied.
    var rotation = Cesium.Matrix3.fromRotationZ(
      Cesium.Math.toRadians(yaw),
      new Cesium.Matrix3()
    );
    var localTransform = Cesium.Matrix4.fromRotationTranslation(
      rotation,
      new Cesium.Cartesian3(-centerEast, -centerNorth, lift),
      new Cesium.Matrix4()
    );
    return Cesium.Matrix4.multiply(
      site.siteEnu,
      localTransform,
      result || new Cesium.Matrix4()
    );
  }

  function computeCameraView(Cesium, site, preset) {
    if (!site || !site.siteEnu) throw new TypeError('site from createSite() is required');
    var distance = number(preset.distanceMeters, 'preset.distanceMeters', undefined);
    var heading = Cesium.Math.toRadians(number(preset.headingDegrees, 'preset.headingDegrees', undefined));
    var pitch = Cesium.Math.toRadians(number(preset.pitchDegrees, 'preset.pitchDegrees', undefined));
    var targetHeight = number(preset.targetHeightMeters, 'preset.targetHeightMeters', 0);
    var roll = Cesium.Math.toRadians(number(preset.rollDegrees, 'preset.rollDegrees', 0));
    if (distance <= 0) throw new RangeError('preset.distanceMeters must be positive');

    var target = site.localPoint(0, 0, targetHeight);
    var localDirection = new Cesium.Cartesian3(
      Math.sin(heading) * Math.cos(pitch),
      Math.cos(heading) * Math.cos(pitch),
      Math.sin(pitch)
    );
    var rotation = Cesium.Matrix4.getMatrix3(site.siteEnu, new Cesium.Matrix3());
    var direction = Cesium.Matrix3.multiplyByVector(
      rotation,
      localDirection,
      new Cesium.Cartesian3()
    );
    var destination = Cesium.Cartesian3.subtract(
      target,
      Cesium.Cartesian3.multiplyByScalar(direction, distance, new Cesium.Cartesian3()),
      new Cesium.Cartesian3()
    );
    return {
      destination: destination,
      orientation: { heading: heading, pitch: pitch, roll: roll },
      target: target
    };
  }

  async function loadModel(Cesium, viewer, options) {
    if (!options || !options.url) throw new TypeError('options.url is required');
    if (!options.modelMatrix) throw new TypeError('options.modelMatrix is required');
    var config = Object.assign({
      shadows: Cesium.ShadowMode.DISABLED,
      allowPicking: false
    }, options.modelOptions || {});
    config.url = options.url;
    config.modelMatrix = Cesium.Matrix4.clone(options.modelMatrix, new Cesium.Matrix4());
    config.show = options.show !== false;
    if (options.credit !== undefined) config.credit = options.credit;
    var model = await Cesium.Model.fromGltfAsync(config);
    viewer.scene.primitives.add(model);
    return model;
  }

  function showOnly(modelsByName, name) {
    if (!Object.prototype.hasOwnProperty.call(modelsByName, name)) {
      throw new Error('unknown model: ' + name);
    }
    Object.keys(modelsByName).forEach(function (key) {
      if (modelsByName[key]) modelsByName[key].show = key === name;
    });
  }

  return {
    createSite: createSite,
    buildModelMatrix: buildModelMatrix,
    computeCameraView: computeCameraView,
    loadModel: loadModel,
    showOnly: showOnly
  };
}));
