from datetime import datetime

from wechat_moment.exporter import format_posts
from wechat_moment.parser import TimelineRow, parse_post


def test_parse_link_post():
    xml = """
    <SnsDataItem>
      <TimelineObject>
        <id>123</id>
        <username>wxid_alice</username>
        <createTime>1778000000</createTime>
        <contentDesc>Hello link</contentDesc>
        <ContentObject>
          <title>Example</title>
          <description>Example description</description>
          <contentUrl>https://example.com/a</contentUrl>
          <type>5</type>
          <mediaList>
            <media>
              <type>2</type>
              <thumb><url>https://example.com/thumb.jpg</url></thumb>
              <url><url>https://example.com/image.jpg</url></url>
            </media>
          </mediaList>
        </ContentObject>
      </TimelineObject>
      <LocalExtraInfo>
        <comment_user_list>
          <user_comment>
            <username>wxid_bob</username>
            <nickname>Bob</nickname>
            <content>Nice</content>
            <create_time>1778000001</create_time>
          </user_comment>
        </comment_user_list>
      </LocalExtraInfo>
    </SnsDataItem>
    """
    post = parse_post(TimelineRow(123, "wxid_alice", xml), "Alice")
    assert post["post_id"] == "123"
    assert post["display_name"] == "Alice"
    assert post["post_type"] == "link"
    assert post["link"]["url"] == "https://example.com/a"
    assert post["media"][0]["thumb_url"] == "https://example.com/thumb.jpg"
    assert post["engagement"]["comment_count"] == 1


def test_parse_text_post():
    xml = """
    <SnsDataItem>
      <TimelineObject>
        <id>456</id>
        <username>wxid_alice</username>
        <createTime>1778000000</createTime>
        <contentDesc>Only text</contentDesc>
        <ContentObject><type>2</type><mediaList /></ContentObject>
      </TimelineObject>
    </SnsDataItem>
    """
    post = parse_post(TimelineRow(456, "wxid_alice", xml), "Alice")
    assert post["text"] == "Only text"
    assert post["post_type"] == "text"
    assert post["media"] == []


def test_jsonl_format_is_valid():
    post = {
        "post_id": "1",
        "username": "wxid",
        "display_name": "Name",
        "timestamp": int(datetime(2026, 5, 1).timestamp()),
        "time": "2026-05-01 00:00:00",
        "text": "hello",
        "post_type": "text",
        "link": None,
        "media": [],
        "engagement": {"like_count": 0, "comment_count": 0, "likes": [], "comments": []},
    }
    out = format_posts([post], "jsonl")
    assert out.count("\n") == 1
    assert '"post_id": "1"' in out


def test_markdown_format_is_readable():
    out = format_posts(
        [
            {
                "time": "2026-05-01 12:00:00",
                "display_name": "Alice",
                "username": "wxid_alice",
                "text": "Hello",
                "post_type": "text",
                "media": [],
                "engagement": {"like_count": 1, "comment_count": 0, "comments": []},
            }
        ],
        "markdown",
    )
    assert "# WeChat Moments Export" in out
    assert "Alice" in out
    assert "Hello" in out
