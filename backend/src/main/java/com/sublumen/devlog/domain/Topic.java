package com.sublumen.devlog.domain;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

/**
 * 블로그 주제. slug 는 URL·API 에 쓰는 값(/posts/{slug}), name 은 화면에 보이는 이름.
 * 게시판에는 sortOrder 가 앞선 주제부터 큰 종이에 붙는다.
 */
@Entity
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Topic {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Integer id;

    @Column(length = 40, nullable = false, unique = true)
    private String slug;

    @Column(length = 30, nullable = false)
    private String name;

    @Column(name = "sort_order", nullable = false)
    private Integer sortOrder;

    public Topic(String slug, String name, Integer sortOrder) {
        this.slug = slug;
        this.name = name;
        this.sortOrder = sortOrder;
    }

    public void rename(String name) {
        this.name = name;
    }

    public void changeSlug(String slug) {
        this.slug = slug;
    }

    public void reorder(Integer sortOrder) {
        this.sortOrder = sortOrder;
    }
}
