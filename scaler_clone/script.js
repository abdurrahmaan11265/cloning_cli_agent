// ============================================
// SCALER CLONE - script.js
// ============================================

document.addEventListener('DOMContentLoaded', function () {

  // ── Navbar scroll effect ──────────────────────────────────────
  const navbar = document.getElementById('navbar');
  window.addEventListener('scroll', function () {
    if (window.scrollY > 10) {
      navbar.classList.add('scrolled');
    } else {
      navbar.classList.remove('scrolled');
    }
  });

  // ── Mobile hamburger menu ─────────────────────────────────────
  const hamburger = document.getElementById('hamburger');
  const navLinks = document.getElementById('navLinks');

  hamburger.addEventListener('click', function () {
    const isOpen = navLinks.style.display === 'flex';
    if (isOpen) {
      navLinks.style.display = 'none';
      hamburger.setAttribute('aria-expanded', 'false');
    } else {
      navLinks.style.display = 'flex';
      navLinks.style.flexDirection = 'column';
      navLinks.style.position = 'absolute';
      navLinks.style.top = '64px';
      navLinks.style.left = '0';
      navLinks.style.right = '0';
      navLinks.style.background = '#ffffff';
      navLinks.style.borderBottom = '1px solid #e2e8f0';
      navLinks.style.padding = '16px 20px';
      navLinks.style.gap = '4px';
      navLinks.style.zIndex = '999';
      hamburger.setAttribute('aria-expanded', 'true');
    }
  });

  // Close mobile menu on outside click
  document.addEventListener('click', function (e) {
    if (!navbar.contains(e.target)) {
      if (window.innerWidth <= 768) {
        navLinks.style.display = 'none';
      }
    }
  });

  // ── Hero canvas animated lines ────────────────────────────────
  const canvas = document.getElementById('heroCanvas');
  if (canvas) {
    const ctx = canvas.getContext('2d');
    let lines = [];
    let animFrameId;

    function resizeCanvas() {
      canvas.width = canvas.offsetWidth;
      canvas.height = canvas.offsetHeight;
    }

    function createLine() {
      return {
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        length: Math.random() * 120 + 60,
        angle: -Math.PI / 4 + (Math.random() - 0.5) * 0.3,
        opacity: Math.random() * 0.15 + 0.03,
        speed: Math.random() * 0.3 + 0.1,
        progress: Math.random(),
      };
    }

    function initLines() {
      lines = [];
      for (let i = 0; i < 20; i++) {
        lines.push(createLine());
      }
    }

    function drawLines() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      lines.forEach(function (line) {
        const startX = line.x + Math.cos(line.angle) * line.length * (line.progress - 0.5);
        const startY = line.y + Math.sin(line.angle) * line.length * (line.progress - 0.5);
        const endX = startX + Math.cos(line.angle) * line.length * 0.3;
        const endY = startY + Math.sin(line.angle) * line.length * 0.3;

        const grad = ctx.createLinearGradient(startX, startY, endX, endY);
        grad.addColorStop(0, 'rgba(0,85,255,0)');
        grad.addColorStop(0.5, 'rgba(0,85,255,' + line.opacity + ')');
        grad.addColorStop(1, 'rgba(6,182,212,0)');

        ctx.beginPath();
        ctx.moveTo(startX, startY);
        ctx.lineTo(endX, endY);
        ctx.strokeStyle = grad;
        ctx.lineWidth = 1;
        ctx.stroke();

        line.progress += line.speed * 0.01;
        if (line.progress > 1.5) {
          Object.assign(line, createLine());
          line.progress = 0;
        }
      });
      animFrameId = requestAnimationFrame(drawLines);
    }

    resizeCanvas();
    initLines();
    drawLines();

    window.addEventListener('resize', function () {
      resizeCanvas();
      initLines();
    });
  }

  // ── Intersection Observer for scroll animations ───────────────
  const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
  };

  const observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, observerOptions);

  // Add fade-in class to animatable elements
  const animatables = document.querySelectorAll(
    '.feature-card, .program-card, .story-card, .instructor-card, .podcast-card'
  );

  animatables.forEach(function (el, index) {
    el.style.opacity = '0';
    el.style.transform = 'translateY(24px)';
    el.style.transition = 'opacity 0.5s ease ' + (index % 4 * 0.1) + 's, transform 0.5s ease ' + (index % 4 * 0.1) + 's';
    observer.observe(el);
  });

  // Override IntersectionObserver to apply visible state
  const visibilityObserver = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
        visibilityObserver.unobserve(entry.target);
      }
    });
  }, observerOptions);

  animatables.forEach(function (el) {
    visibilityObserver.observe(el);
  });

  // ── Marquee pause on hover ────────────────────────────────────
  const marqueeTrack = document.getElementById('marqueeTrack');
  if (marqueeTrack) {
    marqueeTrack.addEventListener('mouseenter', function () {
      marqueeTrack.style.animationPlayState = 'paused';
    });
    marqueeTrack.addEventListener('mouseleave', function () {
      marqueeTrack.style.animationPlayState = 'running';
    });
  }

  // ── Smooth scroll for anchor links ───────────────────────────
  document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
    anchor.addEventListener('click', function (e) {
      const href = this.getAttribute('href');
      if (href === '#') return;
      const target = document.querySelector(href);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        // Close mobile menu if open
        if (window.innerWidth <= 768) {
          navLinks.style.display = 'none';
        }
      }
    });
  });

  // ── CTA button ripple effect ──────────────────────────────────
  document.querySelectorAll('.btn-primary, .btn-outline, .btn-outline-dark').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      const rect = btn.getBoundingClientRect();
      const ripple = document.createElement('span');
      const size = Math.max(rect.width, rect.height);
      const x = e.clientX - rect.left - size / 2;
      const y = e.clientY - rect.top - size / 2;

      ripple.style.cssText = [
        'position:absolute',
        'width:' + size + 'px',
        'height:' + size + 'px',
        'left:' + x + 'px',
        'top:' + y + 'px',
        'background:rgba(255,255,255,0.25)',
        'border-radius:50%',
        'transform:scale(0)',
        'animation:ripple 0.5s ease-out',
        'pointer-events:none'
      ].join(';');

      btn.style.position = 'relative';
      btn.style.overflow = 'hidden';
      btn.appendChild(ripple);
      setTimeout(function () { ripple.remove(); }, 500);
    });
  });

  // Add ripple keyframe
  if (!document.getElementById('ripple-style')) {
    const style = document.createElement('style');
    style.id = 'ripple-style';
    style.textContent = '@keyframes ripple { to { transform: scale(2.5); opacity: 0; } }';
    document.head.appendChild(style);
  }

  // ── Counter animation for stats ───────────────────────────────
  function animateCounter(el, target, suffix) {
    let start = 0;
    const duration = 2000;
    const step = target / (duration / 16);
    const timer = setInterval(function () {
      start += step;
      if (start >= target) {
        start = target;
        clearInterval(timer);
      }
      el.textContent = Math.floor(start) + (suffix || '');
    }, 16);
  }

  // ── Window resize handler ─────────────────────────────────────
  window.addEventListener('resize', function () {
    if (window.innerWidth > 768) {
      navLinks.style.display = '';
      navLinks.style.flexDirection = '';
      navLinks.style.position = '';
      navLinks.style.top = '';
      navLinks.style.left = '';
      navLinks.style.right = '';
      navLinks.style.background = '';
      navLinks.style.borderBottom = '';
      navLinks.style.padding = '';
    }
  });

});
