package git_test

import (
	"testing"

	"gitpeek/internal/git"
)

const sampleDiff = `diff --git a/hello.go b/hello.go
index abc1234..def5678 100644
--- a/hello.go
+++ b/hello.go
@@ -1,5 +1,6 @@
 package main

 func main() {
-	fmt.Println("hello")
+	fmt.Println("hello world")
+	fmt.Println("goodbye")
 }
diff --git a/new.go b/new.go
new file mode 100644
--- /dev/null
+++ b/new.go
@@ -0,0 +1,3 @@
+package main
+
+func helper() {}
`

func TestParseDiff(t *testing.T) {
	result := git.ParseDiff(sampleDiff, "main", "HEAD", "branch")

	if len(result.Files) != 2 {
		t.Fatalf("expected 2 files, got %d", len(result.Files))
	}

	f1 := result.Files[0]
	if f1.Path != "hello.go" {
		t.Errorf("expected path hello.go, got %s", f1.Path)
	}
	if f1.Status != "modified" {
		t.Errorf("expected status modified, got %s", f1.Status)
	}
	if f1.Additions != 2 {
		t.Errorf("expected 2 additions, got %d", f1.Additions)
	}
	if f1.Deletions != 1 {
		t.Errorf("expected 1 deletion, got %d", f1.Deletions)
	}
	if len(f1.Hunks) != 1 {
		t.Fatalf("expected 1 hunk, got %d", len(f1.Hunks))
	}

	f2 := result.Files[1]
	if f2.Status != "added" {
		t.Errorf("expected status added, got %s", f2.Status)
	}
	if f2.Additions != 3 {
		t.Errorf("expected 3 additions, got %d", f2.Additions)
	}

	if result.TotalAdditions != 5 {
		t.Errorf("expected 5 total additions, got %d", result.TotalAdditions)
	}
	if result.TotalDeletions != 1 {
		t.Errorf("expected 1 total deletion, got %d", result.TotalDeletions)
	}
}

func TestParseDiffEmpty(t *testing.T) {
	result := git.ParseDiff("", "main", "HEAD", "staged")
	if len(result.Files) != 0 {
		t.Errorf("expected 0 files for empty diff, got %d", len(result.Files))
	}
}

func TestParseDiffBinary(t *testing.T) {
	binaryDiff := `diff --git a/image.png b/image.png
new file mode 100644
Binary files /dev/null and b/image.png differ
`
	result := git.ParseDiff(binaryDiff, "main", "HEAD", "branch")
	if len(result.Files) != 1 {
		t.Fatalf("expected 1 file, got %d", len(result.Files))
	}
	if !result.Files[0].IsBinary {
		t.Error("expected file to be marked as binary")
	}
}

func TestParseDiffRenamed(t *testing.T) {
	renameDiff := `diff --git a/old.go b/new.go
rename from old.go
rename to new.go
index abc..def 100644
--- a/old.go
+++ b/new.go
@@ -1,3 +1,3 @@
 package main

-func old() {}
+func renamed() {}
`
	result := git.ParseDiff(renameDiff, "main", "HEAD", "branch")
	if len(result.Files) != 1 {
		t.Fatalf("expected 1 file, got %d", len(result.Files))
	}
	if result.Files[0].Status != "renamed" {
		t.Errorf("expected status renamed, got %s", result.Files[0].Status)
	}
}
