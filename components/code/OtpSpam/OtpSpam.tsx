// Spec: components/specs/OtpSpam.md · a generic OTP screen: each "Resend OTP" tap costs one SMS, then the app says stop.
// Box-aware: the phone alone in the card; in a tall (FULL) box a full-height phone with the SMS bill under it.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {ease, popIn, bump} from '../anim';
import {WarnMark} from '../glyphs';
import {PhoneMockup} from '../PhoneMockup/PhoneMockup';
import {areas, type LayoutBox} from '../layout/box';
import {useBox} from '../layout/BoxProvider';
import {fillBox} from '../layout/FillProbe';
import type {Box} from '../worlds/_base/framing';

/** the button's centre, in the screen's own px at u = 1 */
const BUTTON_Y = 196;

/** the OTP screen alone, to put inside any PhoneMockup (`screen`). `u` scales everything. */
export const OtpScreen: React.FC<{taps: number[]; toastAt?: number; u?: number; title?: string; resend?: string; toast?: string; digits?: number;
  /** a tall screen has room for the SMS that were sent: `text` lands on each frame in `at` */
  inbox?: {text: string; at: number[]; from?: string}}> = ({inbox, taps, toastAt, u = 1, title = 'Enter the code we sent', resend = 'Resend OTP', toast = 'Too many attempts', digits = 6}) => {
  const f = useCurrentFrame();
  const tap = [...taps].reverse().find((t) => f >= t - 4);
  const press = tap === undefined ? 0 : Math.max(0, Math.sin(Math.PI * Math.max(0, Math.min(1, (f - tap + 4) / 12))));
  const ripple = tap === undefined ? 1 : ease(f, tap, tap + 14);
  const blocked = toastAt !== undefined && f >= toastAt;
  return (
    <div style={{position: 'relative', width: '100%', height: '100%', fontFamily: inter}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 16 * u, textAlign: 'center', fontWeight: 800, fontSize: 28 * u, color: C.text}}>{title}</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 68 * u, display: 'flex', justifyContent: 'center', gap: 10 * u}}>
        {Array.from({length: digits}, (_, i) => <div key={i} style={{width: 54 * u, height: 68 * u, borderRadius: R, border: BORDER, background: C.surface}} />)}
      </div>
      <div style={{position: 'absolute', left: '50%', top: (BUTTON_Y - 36) * u, height: 72 * u, transform: `translateX(-50%) scale(${1 - 0.1 * press})`, filter: `brightness(${1 - 0.25 * press})`, display: 'flex', alignItems: 'center', padding: `0 ${34 * u}px`, borderRadius: 999, border: BORDER, background: blocked ? C.mute : C.accent, color: blocked ? C.textDim : C.onAccent, fontWeight: 900, fontSize: 32 * u, whiteSpace: 'nowrap'}}>{resend}</div>
      {tap !== undefined && f >= tap && ripple < 1 && <div style={{position: 'absolute', left: '50%', top: BUTTON_Y * u, width: 90 * u, height: 90 * u, borderRadius: 99, border: `${5 * u}px solid ${C.accent2}`, transform: `translate(-50%, -50%) scale(${0.3 + ripple})`, opacity: 1 - ripple}} />}
      {inbox && inbox.at.map((at, i) => {
        if (f < at) return null;
        return (
          <div key={at} style={{position: 'absolute', left: 22 * u, right: 22 * u, top: (BUTTON_Y + 122 + i * 76) * u}}>
            <div style={{...popIn(f, at), boxSizing: 'border-box', height: 68 * u, padding: `0 ${18 * u}px`, borderRadius: R, border: BORDER, background: C.surface, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
              <div style={{fontWeight: 900, fontSize: 22 * u, lineHeight: 1.1, color: C.accent, letterSpacing: '0.06em'}}>{(inbox.from ?? 'SMS').toUpperCase()} · {i + 1}</div>
              <div style={{fontWeight: 600, fontSize: 23 * u, lineHeight: 1.2, color: C.text, whiteSpace: 'nowrap'}}>{inbox.text}</div>
            </div>
          </div>
        );
      })}
      {blocked && (
        <div style={{position: 'absolute', left: 0, right: 0, top: (BUTTON_Y + 48) * u, display: 'flex', justifyContent: 'center'}}>
          <div style={{...popIn(f, toastAt!), display: 'flex', alignItems: 'center', gap: 12 * u, padding: `${12 * u}px ${24 * u}px`, borderRadius: 999, background: C.inkFill, color: C.onInk, fontWeight: 800, fontSize: 28 * u, whiteSpace: 'nowrap'}}><WarnMark size={38 * u} at={toastAt} />{toast}</div>
        </div>
      )}
    </div>
  );
};

export const OtpSpam: React.FC<{
  taps: number[]; toastAt: number;
  /** one frame per SMS actually sent, when its ₹ chip leaves the button (default: just after each tap); leave a blocked tap out */
  chipsAt?: number[];
  /** the cost of one SMS and how to write it */
  cost?: number; currency?: string; tally?: string; note?: string;
  app?: string; tagline?: string;
  /** the SMS text that lands in the tall phone */
  sms?: string;
  resend?: string; toast?: string;
  /** the frame a tap is refused: its ₹ chip appears greyed under the button and dies there; the bill only lights up */
  blockedAt?: number;
  /** card-local rect for the phone in the card (default: centred, <= 55% of the width) */
  rect?: Box; at?: number; out?: number;
}> = ({taps, toastAt, chipsAt, cost = 0.2, currency = '₹', tally = 'SMS bill', note, app = 'Verify your number', tagline = '', sms = 'Your OTP is on its way', resend, toast, blockedAt, rect, at = 0, out = 1e9}) => {
  const f = useCurrentFrame();
  const box = useBox();
  if (f < at - 1 || f > out + 1) return null;
  const chips = chipsAt ?? taps.map((t) => t + 3);
  const tall = (b: LayoutBox) => b.aspect === 'tall';
  const phoneRect = (b: LayoutBox): Box => {
    if (tall(b)) {
      const {main} = areas(b);
      return {x: (b.w - 640) / 2, y: 0, w: 640, h: main.h};
    }
    return rect ?? {x: (b.w - 440) / 2, y: (b.h - 860) / 2, w: 440, h: 860};
  };
  const phone = box.rect(phoneRect);
  const u = box.px((b) => (tall(b) ? 1.3 : 0.92));
  const s = phone.w / 440;
  // chips leave from just under the button, so its label stays readable
  const button = {x: phone.x + phone.w / 2, y: phone.y + 120 * s + (BUTTON_Y + 70) * u};
  const foot = areas(box).foot;
  const landed = chips.filter((c) => f >= c + 22);
  // the figure rolls up as each chip arrives
  const total = chips.reduce((sum, c) => sum + cost * ease(f, c + 18, c + 28), 0);
  const refused = blockedAt === undefined ? 0 : ease(f, blockedAt, blockedAt + 6) * ease(f, blockedAt + 12, blockedAt + 17, 1, 0);
  const showTally = tall(box) && foot !== null;
  const target = showTally ? {x: box.w - 240, y: foot!.y + foot!.h / 2} : {x: phone.x + phone.w + 120, y: phone.y + 60};
  const money = (n: number) => `${currency}${n.toFixed(2)}`;
  return (
    <>
      <div style={{position: 'absolute', left: phone.x, top: phone.y}}>
        <PhoneMockup w={phone.w} h={phone.h} app={app} tagline={tagline} at={at} out={out} screen={<OtpScreen taps={taps} toastAt={toastAt} u={u} resend={resend} toast={toast} inbox={box.aspect === 'tall' ? {text: sms, at: chips.map((c) => c - 6)} : undefined} />} />
      </div>
      {showTally && (
        <div {...fillBox('payoff', 'sms-bill')} style={{position: 'absolute', left: 0, top: foot!.y + 12, width: foot!.w, height: foot!.h - 24, boxSizing: 'border-box', borderRadius: R, border: blockedAt !== undefined && f >= blockedAt + 12 ? `5px solid ${C.accent}` : BORDER, background: C.surface, boxShadow: SHADOW, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 40px'}}>
          <div style={{fontFamily: inter, fontWeight: 900, fontSize: box.fs(34), color: C.text}}>{tally}{note && <div style={{fontWeight: 600, fontSize: 28, color: C.textDim}}>{note}</div>}</div>
          <div style={{fontFamily: mono, fontWeight: 700, fontSize: box.fs(64), color: C.accent, transform: `scale(${landed.length ? bump(f, landed[landed.length - 1] + 22) : 1})`}}>{money(total)}</div>
        </div>
      )}
      {refused > 0 && (
        <div style={{position: 'absolute', left: button.x, top: button.y, transform: 'translate(-50%, -50%)', opacity: refused, padding: '8px 22px', borderRadius: 999, border: `3px dashed ${C.textDim}`, background: C.mute, fontFamily: mono, fontWeight: 700, fontSize: box.fs(34), color: C.textDim, textDecoration: 'line-through', whiteSpace: 'nowrap'}}>{money(cost)}</div>
      )}
      {chips.map((c, i) => {
        if (f < c || f > c + 22) return null;
        const p = ease(f, c, c + 22);
        // tall: off the SMS card's right edge, down clear of the cards; card: up and away from the button
        const start = showTally ? {x: phone.x + phone.w - 40, y: phone.y + 120 * s + (BUTTON_Y + 156 + i * 76) * u} : button;
        const x = start.x + (target.x - start.x) * p;
        const y = start.y + (target.y - start.y) * p - (showTally ? 0 : Math.sin(Math.PI * p) * 120);
        return (
          <div key={i} style={{position: 'absolute', left: x, top: y, transform: 'translate(-50%, -50%)', opacity: 1 - ease(f, c + (showTally ? 18 : 12), c + 22), scale: String(showTally ? 1 - 0.5 * ease(f, c + 16, c + 22) : 1)}}>
            <div style={{...popIn(f, c), padding: '8px 22px', borderRadius: 999, border: BORDER, background: C.surface, boxShadow: SHADOW, fontFamily: mono, fontWeight: 700, fontSize: box.fs(34), color: C.accent, whiteSpace: 'nowrap'}}>{money(cost)}</div>
          </div>
        );
      })}
    </>
  );
};
