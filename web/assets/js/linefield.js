/**
 * 量化线场（Quantized Line Field）
 *
 * 把标记图采样成 60 × 60 的墨量网格，每格量化到四档之一，
 * 再用 1–4px 的竖线段画出来。线宽只有四档，不做连续插值。
 *
 * 取法参考 StyleKit study：每两行采样画一段、段间留 0.7px 缝隙，
 * 四档透明度 0.15 / 0.64 / 0.93 / 1，绘图区为卡片内居中的正方形。
 */
(function () {
  'use strict';

  var GRID = 60;
  var SUPERSAMPLE = 5;
  var SIDE = GRID * SUPERSAMPLE;
  var WIDTHS = [0.38, 1.12, 2.28, 3.8];
  var ALPHAS = [0.15, 0.64, 0.93, 1];
  var MINI_WIDTHS = [0.3, 0.5, 0.8, 1.12];
  var BASE_ALPHA = 0.18;
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  // 取自 logo 的四个色相簇：淡蓝 → 青 → 蓝绿 → 绿。白色背景不参与取色。
  var PALETTE = ['#4fb1d9', '#57b8c9', '#62bba1', '#6dc083'];
  // 导航小标记尺寸太小，用加深后的同色相，保证细线仍可辨认。
  var MINI_PALETTE = ['#438dab', '#4997a5', '#519581', '#59986b'];
  var PALETTE_RGB = PALETTE.map(function (hex) {
    return [
      parseInt(hex.slice(1, 3), 16),
      parseInt(hex.slice(3, 5), 16),
      parseInt(hex.slice(5, 7), 16)
    ];
  });

  function nearestColor(r, g, b) {
    var best = 0;
    var bestDistance = Infinity;
    for (var i = 0; i < PALETTE_RGB.length; i++) {
      var p = PALETTE_RGB[i];
      var dr = r - p[0];
      var dg = g - p[1];
      var db = b - p[2];
      var distance = dr * dr + dg * dg + db * db;
      if (distance < bestDistance) {
        bestDistance = distance;
        best = i;
      }
    }
    return best;
  }

  var inkCache = new Map();
  var fields = [];
  var raf = 0;
  var last = 0;
  var clock = 0;

  var bucket = function (value) {
    return value < 0.12 ? 0 : value < 0.5 ? 1 : value < 0.88 ? 2 : 3;
  };

  /* ---------- 采样 ------------------------------------------------------- */

  function markBounds(image) {
    var width = image.naturalWidth;
    var height = image.naturalHeight;
    var buffer = document.createElement('canvas');
    buffer.width = width;
    buffer.height = height;
    var ctx = buffer.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, 0);

    var pixels = ctx.getImageData(0, 0, width, height).data;
    var minX = width;
    var minY = height;
    var maxX = -1;
    var maxY = -1;

    for (var y = 0; y < height; y++) {
      for (var x = 0; x < width; x++) {
        var i = (y * width + x) * 4;
        var lum = (0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2]) / 255;
        if ((1 - lum) * (pixels[i + 3] / 255) > 0.04) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }

    if (maxX < 0) return { x: 0, y: 0, w: width, h: height };
    return { x: minX, y: minY, w: maxX - minX + 1, h: maxY - minY + 1 };
  }

  function sampleMark(image) {
    var bounds = markBounds(image);
    var scratch = document.createElement('canvas');
    scratch.width = SIDE;
    scratch.height = SIDE;
    var ctx = scratch.getContext('2d', { willReadFrequently: true });

    // 先铺白，兼容带透明通道的源图；源图的白色留白会被裁掉。
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, SIDE, SIDE);

    var scale = Math.min(SIDE / bounds.w, SIDE / bounds.h) * 0.84;
    var width = bounds.w * scale;
    var height = bounds.h * scale;
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(
      image,
      bounds.x, bounds.y, bounds.w, bounds.h,
      (SIDE - width) / 2, (SIDE - height) / 2, width, height
    );

    var pixels = ctx.getImageData(0, 0, SIDE, SIDE).data;
    var ink = new Float32Array(GRID * GRID);
    var tint = new Uint8Array(GRID * GRID);
    var peak = 0;

    for (var gy = 0; gy < GRID; gy++) {
      for (var gx = 0; gx < GRID; gx++) {
        var sum = 0;
        var red = 0;
        var green = 0;
        var blue = 0;

        for (var sy = 0; sy < SUPERSAMPLE; sy++) {
          for (var sx = 0; sx < SUPERSAMPLE; sx++) {
            var index = (((gy * SUPERSAMPLE + sy) * SIDE) + (gx * SUPERSAMPLE + sx)) * 4;
            var r = pixels[index];
            var g = pixels[index + 1];
            var b = pixels[index + 2];
            var alpha = pixels[index + 3] / 255;
            // 以墨量为权重取色：纯白权重为 0，因此白色背景不会渗进颜色。
            var darkness = (1 - (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255) * alpha;
            sum += darkness;
            red += r * darkness;
            green += g * darkness;
            blue += b * darkness;
          }
        }

        var value = sum / (SUPERSAMPLE * SUPERSAMPLE);
        ink[gy * GRID + gx] = value;
        if (value > peak) peak = value;

        if (sum > 0.0001) {
          tint[gy * GRID + gx] = nearestColor(red / sum, green / sum, blue / sum);
        }
      }
    }

    // 归一化墨量，让最深一档稳定落在第 4 档；颜色量化独立进行。
    if (peak > 0.02) {
      for (var i = 0; i < ink.length; i++) ink[i] = Math.min(1, ink[i] / peak);
    }

    scratch.width = 0;
    scratch.height = 0;
    return { ink: ink, tint: tint };
  }

  function loadInk(src) {
    if (!inkCache.has(src)) {
      inkCache.set(src, new Promise(function (resolve, reject) {
        var image = new Image();
        image.decoding = 'async';
        image.onload = function () {
          try {
            resolve(sampleMark(image));
          } catch (error) {
            reject(error);
          }
        };
        image.onerror = function () {
          reject(new Error('标记图加载失败：' + src));
        };
        image.src = src;
      }));
    }
    return inkCache.get(src);
  }

  /* ---------- 漂移噪声 --------------------------------------------------- */

  var noiseLattice = new Float32Array(128 * 128);
  var randomState = 7319;
  for (var n = 0; n < noiseLattice.length; n++) {
    randomState ^= randomState << 13;
    randomState ^= randomState >>> 17;
    randomState ^= randomState << 5;
    noiseLattice[n] = ((randomState >>> 0) / 4294967295) * 2 - 1;
  }

  function noise(x, y) {
    var ix = Math.floor(x);
    var iy = Math.floor(y);
    var fx = x - ix;
    var fy = y - iy;
    fx = fx * fx * (3 - 2 * fx);
    fy = fy * fy * (3 - 2 * fy);
    var a = noiseLattice[(iy & 127) * 128 + (ix & 127)];
    var b = noiseLattice[(iy & 127) * 128 + ((ix + 1) & 127)];
    var c = noiseLattice[((iy + 1) & 127) * 128 + (ix & 127)];
    var d = noiseLattice[((iy + 1) & 127) * 128 + ((ix + 1) & 127)];
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy;
  }

  /* ---------- 主体 ------------------------------------------------------- */

  function LineField(canvas) {
    this.canvas = canvas;
    this.card = canvas.closest('[data-field-card]') || canvas.parentElement;
    this.context = canvas.getContext('2d');
    this.src = canvas.dataset.src;
    this.ink = null;
    this.tint = null;

    this.width = 0;
    this.height = 0;
    this.dpr = 0;
    this.cell = 1;
    this.widthScale = 1;
    this.plotSize = 0;
    this.plotX = 0;
    this.plotY = 0;

    this.dx = new Float32Array(GRID * GRID);
    this.dy = new Float32Array(GRID * GRID);
    this.vx = new Float32Array(GRID * GRID);
    this.vy = new Float32Array(GRID * GRID);

    this.pointer = { x: -9999, y: -9999, lastX: -9999, lastY: -9999, pulse: 0 };
    this.hovered = false;
    this.focused = false;
    this.visible = true;
    this.seed = 17;

    this.tilt = {
      rx: 0, ry: 0, ty: 0,
      vrx: 0, vry: 0, vty: 0,
      targetRx: 0, targetRy: 0, targetTy: 0,
      written: false
    };

    this.statusElement = this.card.querySelector('[data-card-status]');
    this.bind();

    var self = this;
    loadInk(this.src).then(function (field) {
      self.ink = field.ink;
      self.tint = field.tint;
      self.syncSize();
      self.draw(0, 0, false);
      requestFrame();
    }).catch(function (error) {
      console.warn('[linefield] ' + error.message);
    });
  }

  LineField.prototype.bind = function () {
    var self = this;

    this.card.addEventListener('pointerenter', function (event) {
      if (event.pointerType !== 'touch') self.hovered = true;
      self.pulseAt(event, true);
      self.setStatus();
      requestFrame();
    });

    this.card.addEventListener('pointermove', function (event) {
      self.pulseAt(event);
      self.aimTilt(event);
      requestFrame();
    });

    this.card.addEventListener('pointerdown', function (event) {
      self.hovered = true;
      self.pulseAt(event, true);
      self.setStatus();
      requestFrame();
    });

    var leave = function () {
      self.hovered = false;
      self.pointer.pulse = 0;
      self.resetTilt();
      self.setStatus();
      requestFrame();
    };

    this.card.addEventListener('pointerleave', leave);
    this.card.addEventListener('pointercancel', leave);
    this.card.addEventListener('pointerup', function (event) {
      if (event.pointerType === 'touch') leave();
    });

    this.card.addEventListener('focusin', function () {
      self.focused = true;
      self.setStatus();
      requestFrame();
    });

    this.card.addEventListener('focusout', function (event) {
      if (!self.card.contains(event.relatedTarget)) self.focused = false;
      self.setStatus();
      requestFrame();
    });

    if ('ResizeObserver' in window) {
      this.observer = new ResizeObserver(function () {
        if (!self.ink) return;
        self.syncSize();
        self.draw(0, 0, false);
        requestFrame();
      });
      this.observer.observe(this.card);
    }
  };

  LineField.prototype.pulseAt = function (event, impulse) {
    var rect = this.canvas.getBoundingClientRect();
    var x = event.clientX - rect.left;
    var y = event.clientY - rect.top;
    if (impulse || Math.hypot(x - this.pointer.lastX, y - this.pointer.lastY) > 1.5) {
      this.pointer.pulse = 1;
      this.pointer.lastX = x;
      this.pointer.lastY = y;
    }
    this.pointer.x = x;
    this.pointer.y = y;
  };

  LineField.prototype.aimTilt = function (event) {
    if (reducedMotion.matches || event.pointerType === 'touch') return;
    var rect = this.card.getBoundingClientRect();
    var x = (event.clientX - rect.left) / rect.width;
    var y = (event.clientY - rect.top) / rect.height;
    this.tilt.targetRx = 6 * (0.5 - y);
    this.tilt.targetRy = 6 * (x - 0.5);
    this.tilt.targetTy = -6;
    this.card.classList.add('is-lifted');
  };

  LineField.prototype.resetTilt = function () {
    this.tilt.targetRx = 0;
    this.tilt.targetRy = 0;
    this.tilt.targetTy = 0;
    this.card.classList.remove('is-lifted');
  };

  LineField.prototype.setStatus = function () {
    if (!this.statusElement) return;
    var active = this.hovered || this.focused;
    var text = active ? 'SIGNAL FOUND' : 'HOVER TO SCAN';
    if (text !== this.statusElement.textContent) this.statusElement.textContent = text;
    this.statusElement.classList.toggle('is-active', active);
  };

  LineField.prototype.syncSize = function () {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var width = this.card.clientWidth;
    var height = this.card.clientHeight;
    if (!width || !height) return false;
    if (width === this.width && height === this.height && dpr === this.dpr) return false;

    this.width = width;
    this.height = height;
    this.dpr = dpr;
    this.canvas.width = Math.round(width * dpr);
    this.canvas.height = Math.round(height * dpr);
    this.context.setTransform(dpr, 0, 0, dpr, 0, 0);

    // 绘图区为正方形，位在标题与说明之间；其余留白交给纸面。
    var padX = width < 300 ? 24 : 29;
    var top = 78;
    var bottom = height - 142;
    var size = Math.max(120, Math.min(width - padX * 2, bottom - top));

    this.plotSize = size;
    this.plotX = (width - size) / 2;
    this.plotY = top + Math.max(0, (bottom - top - size) / 2);
    this.cell = size / GRID;
    this.widthScale = this.cell / 5.25;

    this.dx.fill(0);
    this.dy.fill(0);
    this.vx.fill(0);
    this.vy.fill(0);
    return true;
  };

  LineField.prototype.draw = function (dt, time, playing) {
    if (!this.ink) return;
    this.syncSize();

    var context = this.context;
    var active = this.hovered || this.focused;
    var pulse = active && playing ? this.pointer.pulse : 0;
    this.pointer.pulse *= Math.exp(-dt * 5.5);

    context.clearRect(0, 0, this.width, this.height);

    var radius = this.plotSize * 0.25;
    var cell = this.cell;
    // 按「取色档 × 线宽档」分组，最多 16 条路径，避免逐段绘制。
    var paths = [];
    for (var c = 0; c < PALETTE.length; c++) {
      paths.push([new Path2D(), new Path2D(), new Path2D(), new Path2D()]);
    }
    var basePath = new Path2D();
    var halfSegment = Math.max(0.35, (cell * 2 - 0.7) / 2);

    for (var row = 0; row < GRID; row += 2) {
      for (var col = 0; col < GRID; col++) {
        var index = row * GRID + col;
        var baseX = this.plotX + (col + 0.5) * cell;
        var baseY = this.plotY + (row + 1) * cell;
        var value = (this.ink[index] + this.ink[index + GRID]) / 2;

        // 向下流动的噪声，只做很小的扰动，保证档位稳定。
        var flow = noise(col * 0.15 + this.seed, row * 0.16 - time * 0.17);
        var signal = value * 0.96 + flow * 0.06 * (0.25 + value * 0.75);
        var level = bucket(signal);

        if (playing) {
          var px = baseX - this.pointer.x;
          var py = baseY - this.pointer.y;
          var distance = Math.max(0.1, Math.hypot(px, py));
          var influence = Math.max(0, 1 - distance / radius);
          var force = influence * influence * pulse * 25;
          var targetX = (px / distance) * force;
          var targetY = (py / distance) * force * 0.58;

          this.vx[index] += ((targetX - this.dx[index]) * 145 - this.vx[index] * 19) * dt;
          this.vy[index] += ((targetY - this.dy[index]) * 145 - this.vy[index] * 19) * dt;
          this.dx[index] += this.vx[index] * dt;
          this.dy[index] += this.vy[index] * dt;
        }

        var x = baseX + (playing ? this.dx[index] : 0);
        var y = baseY + (playing ? this.dy[index] : 0);

        var path = level === 0 ? basePath : paths[this.tint[index]][level];
        path.moveTo(x, y - halfSegment);
        path.lineTo(x, y + halfSegment);
      }
    }

    context.lineCap = 'butt';
    // 底场用极淡的蓝，保持整块线场的色温。
    context.globalAlpha = BASE_ALPHA;
    context.lineWidth = WIDTHS[0] * this.widthScale;
    context.strokeStyle = PALETTE[0];
    context.stroke(basePath);

    for (var color = 0; color < PALETTE.length; color++) {
      context.strokeStyle = PALETTE[color];
      for (var level = 1; level < 4; level++) {
        context.globalAlpha = ALPHAS[level];
        context.lineWidth = WIDTHS[level] * this.widthScale;
        context.stroke(paths[color][level]);
      }
    }
    context.globalAlpha = 1;

    this.advanceTilt(dt);
  };

  LineField.prototype.advanceTilt = function (dt) {
    var tilt = this.tilt;
    var moving = false;

    if (reducedMotion.matches) {
      tilt.rx = 0;
      tilt.ry = 0;
      tilt.ty = 0;
    } else {
      tilt.vrx += (-300 * (tilt.rx - tilt.targetRx) - 34 * tilt.vrx) * dt;
      tilt.vry += (-300 * (tilt.ry - tilt.targetRy) - 34 * tilt.vry) * dt;
      tilt.vty += (-300 * (tilt.ty - tilt.targetTy) - 34 * tilt.vty) * dt;
      tilt.rx += tilt.vrx * dt;
      tilt.ry += tilt.vry * dt;
      tilt.ty += tilt.vty * dt;

      moving = Math.abs(tilt.rx - tilt.targetRx) > 0.01 ||
        Math.abs(tilt.ry - tilt.targetRy) > 0.01 ||
        Math.abs(tilt.ty - tilt.targetTy) > 0.01 ||
        Math.abs(tilt.vrx) > 0.01 ||
        Math.abs(tilt.vry) > 0.01 ||
        Math.abs(tilt.vty) > 0.01;
    }

    if (!moving && tilt.written) return;

    this.card.style.setProperty('--rx', tilt.rx.toFixed(3) + 'deg');
    this.card.style.setProperty('--ry', tilt.ry.toFixed(3) + 'deg');
    this.card.style.setProperty('--ty', tilt.ty.toFixed(2) + 'px');
    tilt.written = moving;
  };

  /* ---------- 导航小标记 ------------------------------------------------- */

  function MiniMark(canvas) {
    this.canvas = canvas;
    this.src = canvas.dataset.src;
    this.ink = null;
    this.tint = null;

    var self = this;
    loadInk(this.src).then(function (field) {
      self.ink = field.ink;
      self.tint = field.tint;
      self.draw();
    }).catch(function (error) {
      console.warn('[linefield] ' + error.message);
    });
  }

  MiniMark.prototype.draw = function () {
    if (!this.ink) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 3);
    var width = this.canvas.clientWidth || 22;
    var height = this.canvas.clientHeight || 26;
    this.canvas.width = Math.round(width * dpr);
    this.canvas.height = Math.round(height * dpr);

    var context = this.canvas.getContext('2d');
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
    context.clearRect(0, 0, width, height);

    var size = Math.min(width, height);
    var offsetX = (width - size) / 2;
    var offsetY = (height - size) / 2;
    var length = (3 / GRID) * size;

    context.lineCap = 'butt';

    for (var col = 1; col < GRID; col += 4) {
      for (var row = 0; row < GRID; row += 3) {
        var index = row * GRID + col;
        var value = this.ink[index];
        if (value < 0.12) continue;
        var level = bucket(value);
        var x = offsetX + ((col + 0.5) / GRID) * size;
        var y = offsetY + (row / GRID) * size;
        context.strokeStyle = MINI_PALETTE[this.tint[index]];
        context.lineWidth = MINI_WIDTHS[level];
        context.beginPath();
        context.moveTo(x, y);
        context.lineTo(x, y + length);
        context.stroke();
      }
    }
  };

  /* ---------- 帧循环 ----------------------------------------------------- */

  function requestFrame() {
    if (!raf && !document.hidden) raf = requestAnimationFrame(frame);
  }

  function frame(now) {
    raf = 0;
    var dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
    last = now;

    var playing = !reducedMotion.matches;
    if (playing) clock += dt;

    var visible = false;
    for (var i = 0; i < fields.length; i++) {
      if (!fields[i].visible) continue;
      visible = true;
      fields[i].draw(dt, clock, playing);
    }

    if (playing && visible) raf = requestAnimationFrame(frame);
  }

  function boot() {
    var canvases = document.querySelectorAll('canvas[data-linefield]');
    for (var i = 0; i < canvases.length; i++) fields.push(new LineField(canvases[i]));

    var minis = document.querySelectorAll('canvas[data-mini-mark]');
    for (var j = 0; j < minis.length; j++) new MiniMark(minis[j]);

    if ('IntersectionObserver' in window) {
      var observer = new IntersectionObserver(function (entries) {
        for (var k = 0; k < entries.length; k++) {
          var field = fields.filter(function (item) {
            return item.card === entries[k].target;
          })[0];
          if (field) field.visible = entries[k].isIntersecting;
        }
        last = 0;
        requestFrame();
      }, { rootMargin: '80px' });
      for (var f = 0; f < fields.length; f++) observer.observe(fields[f].card);
    }

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        cancelAnimationFrame(raf);
        raf = 0;
      } else {
        last = 0;
        requestFrame();
      }
    });

    reducedMotion.addEventListener('change', function () {
      last = 0;
      requestFrame();
    });

    requestFrame();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
