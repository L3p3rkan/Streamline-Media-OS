import { useCallback, useEffect, useState } from 'react';
import { Activity, Monitor, ShieldCheck, Video } from 'lucide-react';

type CodecProbe = {
  id: string;
  label: string;
  mimeType: string;
  width: number;
  height: number;
  bitrate: number;
  frameRate: number;
};

type CodecResult = {
  id: string;
  label: string;
  supported: boolean;
  smooth: boolean | null;
  powerEfficient: boolean | null;
};

type DrmResult = {
  id: string;
  label: string;
  available: boolean | null;
};

type DrmProbe = {
  keySystem: string;
  label: string;
  robustness: string;
};

type HdReport = {
  browser: string;
  display: string;
  codecs: CodecResult[];
  drm: DrmResult[];
  checkedAt: string;
};

const codecProbes: CodecProbe[] = [
  {
    id: 'h264-1080',
    label: 'H.264 / AVC · 1080p',
    mimeType: 'video/mp4; codecs="avc1.640028"',
    width: 1920,
    height: 1080,
    bitrate: 8_000_000,
    frameRate: 30,
  },
  {
    id: 'hevc-4k',
    label: 'HEVC / H.265 · 4K',
    mimeType: 'video/mp4; codecs="hvc1.1.6.L150.B0"',
    width: 3840,
    height: 2160,
    bitrate: 20_000_000,
    frameRate: 30,
  },
  {
    id: 'vp9-4k',
    label: 'VP9 · 4K',
    mimeType: 'video/webm; codecs="vp09.00.51.08"',
    width: 3840,
    height: 2160,
    bitrate: 20_000_000,
    frameRate: 30,
  },
];

function getBrowserName() {
  const edgeVersion = navigator.userAgent.match(/Edg\/([\d.]+)/)?.[1];
  if (edgeVersion) return `Microsoft Edge ${edgeVersion}`;
  if (navigator.userAgent.includes('Firefox/')) return 'Firefox';
  if (navigator.userAgent.includes('Chrome/')) return 'Chromium browser';
  if (navigator.userAgent.includes('Safari/')) return 'Safari';
  return 'Browser not identified';
}

async function checkCodec(probe: CodecProbe): Promise<CodecResult> {
  const video = document.createElement('video');
  const browserReportsSupport = video.canPlayType(probe.mimeType) !== '';
  let mediaCapabilitiesSupport: boolean | null = null;
  let smooth: boolean | null = null;
  let powerEfficient: boolean | null = null;

  if ('mediaCapabilities' in navigator && navigator.mediaCapabilities) {
    try {
      const result = await navigator.mediaCapabilities.decodingInfo({
        type: 'file',
        video: {
          contentType: probe.mimeType,
          width: probe.width,
          height: probe.height,
          bitrate: probe.bitrate,
          framerate: probe.frameRate,
        },
      });
      mediaCapabilitiesSupport = result.supported;
      smooth = result.smooth;
      powerEfficient = result.powerEfficient;
    } catch {
      mediaCapabilitiesSupport = null;
    }
  }

  return {
    id: probe.id,
    label: probe.label,
    supported: browserReportsSupport || mediaCapabilitiesSupport === true,
    smooth,
    powerEfficient,
  };
}

const drmProbes: DrmProbe[] = [
  {
    keySystem: 'com.microsoft.playready.recommendation',
    label: 'PlayReady · SL2000',
    robustness: '2000',
  },
  {
    keySystem: 'com.microsoft.playready.recommendation.3000',
    label: 'PlayReady hardware · SL3000',
    robustness: '3000',
  },
  {
    keySystem: 'com.widevine.alpha',
    label: 'Widevine · secure decode',
    robustness: 'SW_SECURE_DECODE',
  },
];

async function checkDrm(probe: DrmProbe): Promise<DrmResult> {
  if (!navigator.requestMediaKeySystemAccess) {
    return { id: probe.keySystem, label: probe.label, available: null };
  }

  try {
    await navigator.requestMediaKeySystemAccess(probe.keySystem, [{
      initDataTypes: ['cenc'],
      videoCapabilities: [{
        contentType: 'video/mp4; codecs="avc1.42E01E"',
        robustness: probe.robustness,
      }],
    }]);
    return { id: probe.keySystem, label: probe.label, available: true };
  } catch {
    return { id: probe.keySystem, label: probe.label, available: false };
  }
}

function capabilityLabel(result: CodecResult) {
  if (!result.supported) return 'Not reported';
  if (result.smooth === false) return 'Supported; may stutter';
  return 'Supported';
}

function efficiencyLabel(result: CodecResult) {
  if (result.powerEfficient === true) return 'Efficient decode reported';
  if (result.powerEfficient === false) return 'Not marked power-efficient';
  return 'Not reported by browser';
}

export function HdPlaybackCheck() {
  const [report, setReport] = useState<HdReport | null>(null);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');

  const runCheck = useCallback(async () => {
    setChecking(true);
    setError('');
    try {
      const [codecs, drm] = await Promise.all([
        Promise.all(codecProbes.map(checkCodec)),
        Promise.all(drmProbes.map(checkDrm)),
      ]);

      setReport({
        browser: getBrowserName(),
        display: `${window.screen.width} × ${window.screen.height} CSS px · ${window.devicePixelRatio}× scale`,
        codecs,
        drm,
        checkedAt: new Date().toLocaleTimeString(),
      });
    } catch {
      setError('This browser could not complete the capability check. Update Edge and try again.');
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    void runCheck();
  }, [runCheck]);

  return (
    <section className="settings-panel network-panel playback-diagnostics-panel reveal delay-2" aria-labelledby="hd-check-title">
      <div className="panel-overline">Playback quality</div>
      <h2 id="hd-check-title">HD playback check</h2>
      <p>Checks the browser’s reported video and protected-playback capabilities on this PC. The check runs locally; it does not collect account details or send a report.</p>
      <div className="unavailable hd-check-local-note" role="note" data-testid="text-hd-check-local-note">
        For useful results, open Settings in the installed Streamline app on the PC you are testing. The hosted preview only checks the browser and display showing that preview.
      </div>

      <div className="hd-check-toolbar">
        <span className="hd-check-updated" data-testid="text-hd-check-updated">
          {checking ? 'Checking this browser…' : report ? `Checked at ${report.checkedAt}` : 'Not checked yet'}
        </span>
        <button
          className="clear-button hd-check-button"
          type="button"
          data-testid="button-run-hd-check"
          onClick={() => void runCheck()}
          disabled={checking}
        >
          <Activity size={16} /> {checking ? 'Checking…' : 'Run check again'}
        </button>
      </div>
      {error && <div className="inline-status" role="status" data-testid="status-hd-check-error">{error}</div>}

      {report && (
        <div className="hd-check-results" aria-live="polite">
          <div className="hd-check-card" data-testid="text-hd-browser">
            <div className="hd-check-card-heading"><Monitor size={15} /> Browser</div>
            <strong>{report.browser}</strong>
          </div>
          <div className="hd-check-card" data-testid="text-hd-display">
            <div className="hd-check-card-heading"><Monitor size={15} /> Browser-reported display</div>
            <strong>{report.display}</strong>
            <span>This is not a measurement of HDCP or physical panel capability.</span>
          </div>

          {report.codecs.map((codec) => (
            <div className="hd-check-card" key={codec.id} data-testid={`text-hd-codec-${codec.id}`}>
              <div className="hd-check-card-heading"><Video size={15} /> {codec.label}</div>
              <strong>{capabilityLabel(codec)}</strong>
              <span>{efficiencyLabel(codec)}</span>
            </div>
          ))}

          {report.drm.map((drm) => (
            <div className="hd-check-card" key={drm.id} data-testid={`text-hd-drm-${drm.id}`}>
              <div className="hd-check-card-heading"><ShieldCheck size={15} /> {drm.label}</div>
              <strong>{drm.available === true ? 'Available' : drm.available === false ? 'Not exposed here' : 'API unavailable'}</strong>
              <span>This does not confirm HDCP, provider approval, or the resolution actually streamed.</span>
            </div>
          ))}
        </div>
      )}

      <div className="hd-check-guidance" data-testid="text-hd-check-guidance">
        <strong>What this check cannot confirm</strong>
        <p>It cannot measure the resolution a service actually sends, your subscription tier, internet speed, or HDCP on the monitor and cable. Those are controlled by the provider and Windows display path.</p>
        <ul>
          <li>For Netflix HD, check the plan, title quality label, playback quality set to Auto or High, and a steady connection (Netflix recommends 5 Mbps for 1080p).</li>
          <li>For Netflix 4K, Netflix lists a compatible plan, 15 Mbps, HEVC, and a 4K/60 Hz display path with HDCP 2.2. Its Intel CPU baseline is 7th generation or newer, so your i5-1240P meets that part.</li>
        </ul>
        <p>Browser support is not a guarantee that every service will stream above 720p. Check a service’s own quality indicator before changing hardware settings.</p>
      </div>
    </section>
  );
}
