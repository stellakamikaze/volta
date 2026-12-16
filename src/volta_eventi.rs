//! Volta (#7036): the wait between two rounds of the window's event loop. Herdr slept 500 ms after every
//! round, so news from the core showed up to half a second late. Here the round starts on the news itself,
//! and 500 ms stays the longest wait, for the work that has no event of its own. Kept out of window.rs so a
//! new tag of Herdr merges there with only the hooks.

use crate::hc::{EventLines, Stream};
use gpui::BackgroundExecutor;
use std::future::{Future, poll_fn};
use std::pin::pin;
use std::task::Poll;
use std::time::Duration;

/// The longest wait: the pace of the rounds when the core says nothing.
pub(crate) const IDLE: Duration = Duration::from_millis(500);
/// The shortest time between two rounds: a burst of events costs at most 10 rounds a second.
const GAP: Duration = Duration::from_millis(100);
/// One change arrives as several events (status, title, turn): the round waits for the rest of them.
const GATHER: Duration = Duration::from_millis(20);
/// How often the machines, which send no events, are asked for.
pub(crate) const MACHINES: Duration = Duration::from_millis(2500);

/// What the wait read from the stream, for the round that follows.
#[derive(Debug, Default, PartialEq)]
pub(crate) struct News {
    pub docs: bool,
    pub terminals: bool,
    /// The stream ended: subscribe again.
    pub closed: bool,
}

/// Waits for news that changes something, at most IDLE. Heartbeats and spinning titles don't end it.
/// `credit` gives the bytes read back to the core. A stream that ended waits the whole IDLE, as having none
/// does: a core that keeps dropping it is asked twice a second.
pub(crate) async fn wait(events: Option<&async_channel::Receiver<Stream>>, lines: &mut EventLines, executor: &BackgroundExecutor, credit: impl Fn(usize)) -> News {
    let mut news = News::default();
    let mut idle = executor.timer(IDLE);
    let gap = executor.timer(GAP);
    let Some(events) = events else {
        idle.await;
        return news;
    };
    loop {
        let event = {
            let mut next = pin!(events.recv());
            poll_fn(|cx| match next.as_mut().poll(cx) {
                Poll::Ready(event) => Poll::Ready(Some(event)),
                Poll::Pending => pin!(&mut idle).poll(cx).map(|_| None),
            }).await
        };
        match event {
            None => return news,
            Some(Ok(Stream::Data(bytes))) => {
                let pushed = lines.push(&bytes);
                credit(bytes.len());
                news.docs |= pushed.docs;
                news.terminals |= pushed.terminals;
                if news.docs || news.terminals {
                    executor.timer(GATHER).await;
                    gap.await;
                    return news;
                }
            }
            Some(_) => {
                news.closed = true;
                idle.await;
                return news;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};
    use std::cell::Cell;
    use std::rc::Rc;

    fn event(seq: u64, kind: &str, data: Value) -> Stream {
        Stream::Data(format!("{}\n", json!({"method": "event", "params": {"seq": seq, "type": kind, "terminal": "t1", "data": data}})).into_bytes())
    }

    /// Starts a wait, sends `events` after `quiet`, and says how long the wait took (10 ms steps) and what it read.
    fn run(cx: &mut gpui::TestAppContext, quiet: u64, events: Vec<Stream>) -> (u64, News, usize) {
        let (tx, rx) = async_channel::unbounded();
        let (done, credited) = (Rc::new(Cell::new(None)), Rc::new(Cell::new(0)));
        let executor = cx.executor();
        let (out, sum, background) = (done.clone(), credited.clone(), executor.clone());
        cx.foreground_executor().spawn(async move {
            let mut lines = EventLines::new(&json!({"seq": 1, "terminals": [{"address": "t1", "state": "live", "title": "✳ Fix the tests", "labels": {}}]}));
            let news = wait(Some(&rx), &mut lines, &background, |n| sum.set(sum.get() + n)).await;
            out.set(Some(news));
        }).detach();
        cx.run_until_parked();
        let mut events = Some(events);
        for ms in (0..=1000).step_by(10) {
            if ms >= quiet && let Some(events) = events.take() {
                for e in events { tx.try_send(e).unwrap(); }
                cx.run_until_parked();
            }
            if let Some(news) = done.take() { return (ms, news, credited.get()); }
            executor.advance_clock(Duration::from_millis(10));
            cx.run_until_parked();
        }
        panic!("the wait never ended");
    }

    #[gpui::test]
    fn news_after_a_quiet_stretch_starts_the_round_at_once(cx: &mut gpui::TestAppContext) {
        let (ms, news, credited) = run(cx, 200, vec![event(2, "status", json!({"status": "idle"}))]);
        assert_eq!((ms, news), (220, News { terminals: true, ..Default::default() }));
        assert!(credited > 0, "the bytes read go back to the core");
        let (ms, news, _) = run(cx, 200, vec![event(2, "doc", Value::Null)]);
        assert_eq!((ms, news), (220, News { docs: true, ..Default::default() }));
    }

    #[gpui::test]
    fn news_right_after_a_round_waits_for_the_gap(cx: &mut gpui::TestAppContext) {
        assert_eq!(run(cx, 0, vec![event(2, "status", json!({"status": "idle"}))]).0, 100);
    }

    #[gpui::test]
    fn silence_heartbeats_and_spinning_titles_keep_the_old_pace(cx: &mut gpui::TestAppContext) {
        assert_eq!(run(cx, 0, vec![]), (500, News::default(), 0));
        let noise = vec![
            Stream::Data(b"{\"method\":\"heartbeat\"}\n".to_vec()),
            event(2, "title", json!({"title": "✶ Fix the tests"})),
        ];
        let (ms, news, _) = run(cx, 200, noise);
        assert_eq!((ms, news), (500, News::default()));
        assert_eq!(run(cx, 200, vec![event(2, "title", json!({"title": "✳ Ship it"}))]).0, 220);
    }

    #[gpui::test]
    fn a_stream_that_ended_is_not_retried_in_a_spin(cx: &mut gpui::TestAppContext) {
        let (ms, news, _) = run(cx, 0, vec![Stream::Lost]);
        assert_eq!((ms, news), (500, News { closed: true, ..Default::default() }));
    }
}
