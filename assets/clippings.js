/* Clippings: archive filters (with ?cy= deep link) and a zoomable scan viewer. */
(function(){
  "use strict";
  var list = document.getElementById("clip-list");
  if(list){
    var cards = Array.prototype.slice.call(list.children);
    var q = document.getElementById("f-q"), cy = document.getElementById("f-cy"), sp = document.getElementById("f-sport"),
        dec = document.getElementById("f-dec"), pa = document.getElementById("f-paper"), reset = document.getElementById("f-reset"),
        count = document.getElementById("clip-count"), empty = document.getElementById("clip-empty");
    var params = new URLSearchParams(location.search);
    if(params.get("cy")) cy.value = params.get("cy");
    if(params.get("decade")) dec.value = params.get("decade");
    function apply(){
      var qs = (q.value || "").trim().toLowerCase(), n = 0;
      cards.forEach(function(c){
        var ok = (!qs || c.getAttribute("data-q").indexOf(qs) !== -1) &&
          (!cy.value || (" " + c.getAttribute("data-cy") + " ").indexOf(" " + cy.value + " ") !== -1) &&
          (!sp.value || c.getAttribute("data-sport") === sp.value) &&
          (!dec.value || c.getAttribute("data-dec") === dec.value) &&
          (!pa.value || c.getAttribute("data-paper") === pa.value);
        c.hidden = !ok; if(ok) n++;
      });
      count.textContent = n === 1 ? "1 clipping" : n + " clippings";
      empty.hidden = n !== 0;
      var u = new URL(location.href);
      if(cy.value) u.searchParams.set("cy", cy.value); else u.searchParams.delete("cy");
      if(dec.value) u.searchParams.set("decade", dec.value); else u.searchParams.delete("decade");
      history.replaceState(null, "", u);
    }
    [q, cy, sp, dec, pa].forEach(function(el){ el.addEventListener(el === q ? "input" : "change", apply); });
    reset.addEventListener("click", function(){ q.value = ""; cy.value = ""; sp.value = ""; dec.value = ""; pa.value = ""; apply(); });
    apply();
  }

  var stage = document.querySelector(".vw-stage");
  if(stage){
    var img = stage.querySelector(".vw-img"), pct = document.querySelector(".vw-pct");
    var natW = parseInt(img.getAttribute("width"), 10), natH = parseInt(img.getAttribute("height"), 10);
    var fit = 1, scale = 1, zoomed = false;
    function fitScale(){
      var w = stage.clientWidth - 2, h = stage.clientHeight - 2;
      return Math.min(w / natW, h / natH) * (natH / natW > 2.2 ? 2.2 : 1);   // tall page cuts: fit to width-ish
    }
    function setScale(s, cx, cy){
      var prev = img.getBoundingClientRect();
      var rx = cx === undefined ? 0.5 : (stage.scrollLeft + cx) / Math.max(1, img.offsetWidth);
      var ry = cy === undefined ? 0 : (stage.scrollTop + cy) / Math.max(1, img.offsetHeight);
      scale = Math.max(fit, Math.min(s, Math.max(4, fit * 6)));
      img.style.width = Math.round(natW * scale) + "px";
      zoomed = scale > fit * 1.01;
      stage.classList.toggle("zoomed", zoomed);
      pct.textContent = zoomed ? Math.round(scale / fit * 100) + "%" : "Fit";
      if(cx !== undefined){ stage.scrollLeft = rx * img.offsetWidth - cx; stage.scrollTop = ry * img.offsetHeight - cy; }
      else if(!zoomed){ stage.scrollLeft = 0; stage.scrollTop = 0; }
      else { stage.scrollLeft = (img.offsetWidth - stage.clientWidth) / 2; }
    }
    function refit(){ fit = Math.min(fitScale(), 3); setScale(zoomed ? Math.max(scale, fit) : fit); }
    document.querySelectorAll(".vw-b").forEach(function(b){
      b.addEventListener("click", function(){
        var z = b.getAttribute("data-z");
        if(z === "in") setScale(scale * 1.5); else if(z === "out") setScale(scale / 1.5); else setScale(fit);
      });
    });
    stage.addEventListener("keydown", function(e){
      if(e.key === "+" || e.key === "=") { setScale(scale * 1.5); e.preventDefault(); }
      else if(e.key === "-") { setScale(scale / 1.5); e.preventDefault(); }
      else if(e.key === "0") { setScale(fit); e.preventDefault(); }
    });
    var down = null, moved = false;
    stage.addEventListener("pointerdown", function(e){
      if(e.pointerType !== "mouse") return;
      down = {x: e.clientX, y: e.clientY, l: stage.scrollLeft, t: stage.scrollTop}; moved = false;
    });
    window.addEventListener("pointermove", function(e){
      if(!down) return;
      var dx = e.clientX - down.x, dy = e.clientY - down.y;
      if(Math.abs(dx) + Math.abs(dy) > 4){ moved = true; stage.classList.add("dragging"); }
      if(zoomed){ stage.scrollLeft = down.l - dx; stage.scrollTop = down.t - dy; }
    });
    window.addEventListener("pointerup", function(e){
      if(!down) return;
      var r = stage.getBoundingClientRect();
      if(!moved){ if(zoomed && scale >= fit * 3.3) setScale(fit); else setScale(scale * 1.8, e.clientX - r.left, e.clientY - r.top); }
      down = null; stage.classList.remove("dragging");
    });
    stage.addEventListener("dblclick", function(e){ e.preventDefault(); });
    if(img.complete) refit(); else img.addEventListener("load", refit);
    window.addEventListener("resize", refit);
  }
})();
