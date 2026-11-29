parent_rakefile = File.expand_path('../Rakefile', __dir__)
load parent_rakefile if File.file?(parent_rakefile)

task :upload_manuals do
    upload_yc("hd-downloads", "root/user-manual-en.pdf", "user-manual-en.pdf")
    upload_yc("hd-downloads", "root/user-manual-ru.pdf", "user-manual-ru.pdf")
end

task :prep do
    sh "cp ../hobd/changelog_ru ./ru/changelog_ru.md"
    sh "cp ../hobd/changelog_en ./en/changelog_en.md"
end

desc "Validate the WebP Q75 documentation image policy"
task :check_images do
    sh "python3 _tools/webp_assets.py check"
end

desc "Build HTML without refreshing changelogs"
task :html => :check_images do
    ENV['LANG'] = 'C.UTF-8'
    ENV['LC_ALL'] = 'C.UTF-8'
    sh "bundle exec jekyll b"
    Rake::Task[:relativize_urls].invoke
end

desc "Build HTML and refresh changelogs"
task :build => [:check_images, :prep, :html]

desc "Build PDF manuals from current HTML (both languages, or pdf[en]/pdf[ru])"
task :pdf, [:lang] do |_, args|
    languages = args[:lang] ? [args[:lang]] : %w[en ru]
    abort 'PDF language must be en or ru' unless (languages - %w[en ru]).empty?
    Rake::Task[:html].invoke
    sh 'node', '_tools/build_pdf.cjs', *languages
end

desc "Alias for pdf[en]/pdf[ru]; defaults to both manuals"
task :build_pdf, [:lang] do |_, args|
    Rake::Task[:pdf].invoke(args[:lang])
end

task :run_dev do
    sh "bundle exec jekyll s"
end

task :relativize_urls do
  puts "Converting absolute URLs to relative..."
  
  Dir.glob("_site/**/*.html").each do |file|
    content = File.read(file)
    
    # Calculate depth based on file path relative to _site
    relative_path = file.sub('_site/', '')
    depth = relative_path.split('/').size - 1
    depth = 0 if depth < 0
    prefix = depth > 0 ? ('../' * depth) : './'
    
    # Convert absolute internal paths to relative
    modified = content.gsub(/(href|src)="\/([^"]*)"/) do
      attr = $1
      path = $2
      
      # Skip if it's a protocol-relative URL (starts with //)
      next "#{attr}=\"/#{path}\"" if path.start_with?('/')
      
      # For root path
      if path.empty?
        "#{attr}=\"#{prefix}index.html\""
      else
        "#{attr}=\"#{prefix}#{path}\""
      end
    end
    
    File.write(file, modified) if modified != content
  end
  
  puts "Done!"
end
